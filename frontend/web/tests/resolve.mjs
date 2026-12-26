// The sources import each other without an ending, as the bundler likes it; Node wants one.
import { registerHooks } from "node:module";

registerHooks({
  resolve(what, context, next) {
    if (/^\.{1,2}\//.test(what) && !/\.\w+$/.test(what)) return next(`${what}.ts`, context);
    return next(what, context);
  },
});
