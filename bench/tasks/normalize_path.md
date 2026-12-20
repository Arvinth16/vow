# normalize_path

`normalize_path(p: str) -> str`

Normalize a Unix-style path string without touching the file system.

- The path is absolute if it starts with `/`; otherwise it is relative.
- Split on `/`. Ignore empty segments (from repeated or trailing slashes) and `.` segments.
- A `..` segment removes the previous kept segment if there is one and it is not itself `..`. Otherwise, in an absolute path the `..` is dropped (you cannot go above the root), and in a relative path the `..` is kept.
- Absolute result: `/` followed by the kept segments joined with `/` (the root alone is `"/"`). Relative result: the kept segments joined with `/`, or `"."` if none are left.

Examples: `normalize_path("/../a") == "/a"`, `normalize_path("../../a") == "../../a"`, `normalize_path("a/./b/../c") == "a/c"`, `normalize_path("//a//b/") == "/a/b"`, `normalize_path("a/..") == "."`.
