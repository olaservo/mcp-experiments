We publish a large set of modules from one repository, and some of them need each other in a circle. Write the part of our release tool that works out the order, in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn release_groups(modules: Vec<str>, needs: Vec<(str, str)>) -> Vec<Vec<str>>`

Each pair `(a, b)` in `needs` says that module `a` needs module `b`. Modules that need each other, directly or through others, go out together as one group. Every other module is a group of its own. A group comes after all the groups it needs, and groups that do not depend on each other may come in either order. Inside a group, keep the order of `modules`.

Every module appears exactly once. Pairs that name an unknown module are ignored, and a module may list itself. We have about 25,000 modules, some in very long chains.
