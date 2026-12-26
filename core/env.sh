# Rust on this PC lives on E: and is not on the PATH. Elsewhere this file changes nothing.
if [ -d /e/chandan/.tools/rust/cargo/bin ]; then
  export RUSTUP_HOME=E:/chandan/.tools/rust/rustup CARGO_HOME=E:/chandan/.tools/rust/cargo
  export PATH="/e/chandan/.tools/rust/cargo/bin:$PATH"
fi
