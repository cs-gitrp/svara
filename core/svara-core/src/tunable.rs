//! Numbers that were set by a search, with their names, so that the search can change them and nobody else has to.

/// Makes a struct of named numbers with the ones we chose.
#[macro_export]
macro_rules! tunable {
    ($(#[$about:meta])* $what:ident: $($(#[$doc:meta])* $name:ident = $value:expr;)*) => {
        $(#[$about])*
        #[derive(Clone, Copy, Debug)]
        #[allow(missing_docs)]
        pub struct $what { $($(#[$doc])* pub $name: f64,)* }

        impl $what {
            /// The ones we use.
            pub const CHOSEN: Self = Self { $($name: $value,)* };
            /// Changes one by its name, for a search. False when there is none called that.
            pub fn set(&mut self, name: &str, to: f64) -> bool {
                match name {
                    $(stringify!($name) => self.$name = to,)*
                    _ => return false,
                }
                true
            }
        }
    };
}
