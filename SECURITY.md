# Security

Report security problems privately through GitHub: the Security tab, then "Report a vulnerability". Please don't open a public issue.

Morral has no network code of its own. It talks to llamafile over a Unix socket in a private folder, and llamafile's server sandboxes itself with seccomp: no outgoing connections, no writing files, no starting programs, and with `--confine-reads` no reading outside its own folders. Everything else is left to Tails. Morral does not protect against someone watching the screen, a compromised computer, or a model that is wrong or slanted. A stick can be altered on its way to the person who gets it, and the `SHA256SUMS` on it altered along with it; releases are not signed yet. No one outside the project has audited Morral.
