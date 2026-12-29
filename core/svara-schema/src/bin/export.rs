//! Writes what the other languages need, from the one place the types are written: the JSON Schema, and from it the TypeScript
//! types with the table of rights. `core/schema.sh` puts them where they belong and makes the Python types from the schema.

use std::{env, fs, path::Path};

use serde_json::Value;
use svara_schema::{sing, Kind, Owner, Page, Phrase, Rights};

fn main() {
    let out = env::args().nth(1).expect("a folder to write to");
    let write = |name: &str, text: String| fs::write(Path::new(&out).join(name), text).expect("the folder can be written to");

    let schema = serde_json::to_value(schemars::schema_for!(Phrase)).expect("a schema is JSON");
    write("phrase.schema.json", serde_json::to_string_pretty(&schema).expect("and stays JSON") + "\n");

    // Yaman's first words, as an example for every language and for the first sound of a new visitor
    let page = Page { sargam: "N. R G - ~R - S -", taal: Some(("teentaal", 8)), matra_ms: 640, sa_hz: 146.83 };
    let yaman = sing(&page, "yaman-1".to_owned(), 1_798_243_200_000).expect("this is sargam");
    write("yaman.json", serde_json::to_string(&yaman).expect("a phrase is JSON") + "\n");

    let mut ts = String::from("// Written by core/schema.sh from core/svara-schema. Change it there.\n");
    ts += &declare("Phrase", &schema);
    for (name, one) in schema["$defs"].as_object().expect("the parts of a phrase") {
        ts += &declare(name, one);
    }
    let mut py = String::from("# Written by core/schema.sh from core/svara-schema. Change it there.\n");
    py += "\"\"\"The most that can ever be allowed, by where a phrase was heard and whose it is.\"\"\"\n\n";
    py += "from svara_schema.phrase import Kind, Owner, Rights\n\nMOST = {\n";
    ts += "\n/** The most that can ever be allowed, by where a phrase was heard and whose it is. */\nexport const MOST = {\n";
    for kind in [Kind::Mic, Kind::Tab, Kind::Upload, Kind::Lesson, Kind::Clip, Kind::Generated] {
        for owner in [Owner::Me, Owner::Other, Owner::Svara] {
            let r = Rights::most(kind, owner);
            let rights = format!("{{ save: {}, export: {}, share: {}, send: {} }}", r.save, r.export, r.share, r.send);
            ts += &format!("  {}_{}: {rights},\n", name(&kind), name(&owner));
            let say = |b: bool| if b { "True" } else { "False" };
            let rights = format!("save={}, export={}, share={}, send={}", say(r.save), say(r.export), say(r.share), say(r.send));
            py += &format!("    (Kind.{}, Owner.{}): Rights({rights}),\n", name(&kind), name(&owner));
        }
    }
    ts += "} as const satisfies Record<`${Kind}_${Owner}`, Rights>;\n";
    write("phrase.ts", ts);
    write("rights.py", py + "}\n");
}

/// The name something has in JSON, without its quotes.
fn name(v: &impl serde::Serialize) -> String {
    serde_json::to_string(v).expect("a name is JSON").trim_matches('"').to_owned()
}

fn about(v: &Value, before: &str) -> String {
    v["description"].as_str().map_or(String::new(), |d| format!("{before}/** {} */\n", d.replace('\n', " ")))
}

fn declare(name: &str, v: &Value) -> String {
    let head = format!("\n{}export type {name} = ", about(v, ""));
    let Some(fields) = v["properties"].as_object() else { return format!("{head}{};\n", kind(v)) };
    let all = v["required"].as_array().expect("every field is required, even when it is null");
    let lines: String = fields
        .iter()
        .map(|(field, one)| {
            // a field that may be missing would come back different from a trip
            assert!(all.iter().any(|r| r == field) || kind(one).ends_with("| null"), "{name}.{field}");
            format!("{}  {field}: {};\n", about(one, "  "), kind(one))
        })
        .collect();
    format!("{head}{{\n{lines}}};\n")
}

/// The part of JSON Schema that our types use. Anything else stops the build, so it can't be translated wrongly in silence.
fn kind(v: &Value) -> String {
    let join = |all: &Vec<Value>, each: &dyn Fn(&Value) -> String| all.iter().map(each).collect::<Vec<_>>().join(" | ");
    if let Some(to) = v["$ref"].as_str() {
        return to.rsplit('/').next().expect("a name").to_owned();
    }
    if let Some(one) = v.get("const") {
        return one.to_string();
    }
    if let Some(all) = v["enum"].as_array() {
        return join(all, &ToString::to_string);
    }
    if let Some(all) = v["oneOf"].as_array().or(v["anyOf"].as_array()) {
        return join(all, &kind);
    }
    let simple = |t: &str| match t {
        "string" | "boolean" | "null" => t.to_owned(),
        "integer" | "number" => "number".to_owned(),
        "array" => match kind(&v["items"]) {
            of if of.contains(' ') => format!("({of})[]"),
            of => format!("{of}[]"),
        },
        other => panic!("no TypeScript for {other}"),
    };
    match &v["type"] {
        Value::String(t) => simple(t),
        Value::Array(all) => join(all, &|t| simple(t.as_str().expect("a type has a name"))),
        _ => panic!("no TypeScript for {v}"),
    }
}
