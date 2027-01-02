# Changelog

## [2.8.0](https://github.com/edjchapman/claude-code-config/compare/2.7.0...2.8.0) (2027-01-02)


### Features

* **plugins:** bump mattpocock-skills to v1.3.2 ([#297](https://github.com/edjchapman/claude-code-config/issues/297)) ([27e4600](https://github.com/edjchapman/claude-code-config/commit/27e46006624e4c1c165d3b5d52612ef1e18bed1a))

## [2.7.0](https://github.com/edjchapman/claude-code-config/compare/2.6.2...2.7.0) (2027-01-01)


### Features

* **settings:** turn off idle compaction ([#285](https://github.com/edjchapman/claude-code-config/issues/285)) ([dddfe50](https://github.com/edjchapman/claude-code-config/commit/dddfe505e61e41c46511d685b84ff15759bb4165))


### Bug Fixes

* **hooks:** run ruff check and local formatters from the edited file's repo ([#291](https://github.com/edjchapman/claude-code-config/issues/291)) ([34b01ac](https://github.com/edjchapman/claude-code-config/commit/34b01aca0cca87022d91a6a1b6c888778dec5451))
* **hooks:** run ruff format only in repos that use it ([#290](https://github.com/edjchapman/claude-code-config/issues/290)) ([093078d](https://github.com/edjchapman/claude-code-config/commit/093078d2e2afbc1dc5c7302652ced512a735470f))
* **scripts:** feed grep -q from a non-pipe input under pipefail ([#296](https://github.com/edjchapman/claude-code-config/issues/296)) ([32aba96](https://github.com/edjchapman/claude-code-config/commit/32aba96b94bd300b2812c90462c4ea659ccd25b5))
* **scripts:** leave a project's own agents, skills and rules in place ([#288](https://github.com/edjchapman/claude-code-config/issues/288)) ([a712aff](https://github.com/edjchapman/claude-code-config/commit/a712affe693a2609e2897545b533b196db7b3efa))
* **scripts:** skip stray directories when installing tooling ([#287](https://github.com/edjchapman/claude-code-config/issues/287)) ([4bbd035](https://github.com/edjchapman/claude-code-config/commit/4bbd035bb817437d1f4c97383850ddc4a058b4b0))
* **settings:** keep Opus at high effort after the move to Opus 5.6 ([#295](https://github.com/edjchapman/claude-code-config/issues/295)) ([9a1632b](https://github.com/edjchapman/claude-code-config/commit/9a1632b1e0ee13b99892b9c600cb5fd5fd61bc8b))
* **skills:** make ccc-later fill every field its template has ([#289](https://github.com/edjchapman/claude-code-config/issues/289)) ([9786ec1](https://github.com/edjchapman/claude-code-config/commit/9786ec143ac9e7386b0f8bd2548b444cb5833c46))

## [2.6.2](https://github.com/edjchapman/claude-code-config/compare/2.6.1...2.6.2) (2026-12-10)


### Performance Improvements

* **hooks:** run the slowest test file at stop only when the usage review changed ([#279](https://github.com/edjchapman/claude-code-config/issues/279)) ([c5aa430](https://github.com/edjchapman/claude-code-config/commit/c5aa430a2f234d3f16702b5a8c2bc86be5505206))

## [2.6.1](https://github.com/edjchapman/claude-code-config/compare/2.6.0...2.6.1) (2026-12-07)


### Bug Fixes

* **scripts:** stop the installers deleting a user's own files ([#277](https://github.com/edjchapman/claude-code-config/issues/277)) ([4a79c10](https://github.com/edjchapman/claude-code-config/commit/4a79c101ff19133b5790413ae49b2a77577b9bdd))

## [2.6.0](https://github.com/edjchapman/claude-code-config/compare/2.5.1...2.6.0) (2026-12-07)


### Features

* **settings:** stop syncing claude.ai plugins into every session ([#268](https://github.com/edjchapman/claude-code-config/issues/268)) ([367edb9](https://github.com/edjchapman/claude-code-config/commit/367edb93b04096f3e8f5adb860664ec008984345))


### Bug Fixes

* **hooks:** give the session-end logger five seconds at exit ([#269](https://github.com/edjchapman/claude-code-config/issues/269)) ([6e91fd9](https://github.com/edjchapman/claude-code-config/commit/6e91fd9ca5035373f956b57f7dca8248619e9d28))
* **skills:** check settings keys against the settings reference page ([#273](https://github.com/edjchapman/claude-code-config/issues/273)) ([672f21b](https://github.com/edjchapman/claude-code-config/commit/672f21b6cec30322c3bfe38f9f94abd6ab79d960))

## [2.5.1](https://github.com/edjchapman/claude-code-config/compare/2.5.0...2.5.1) (2026-12-07)


### Bug Fixes

* **settings:** leave iTerm2's own hook registration alone on sync ([#271](https://github.com/edjchapman/claude-code-config/issues/271)) ([15f351e](https://github.com/edjchapman/claude-code-config/commit/15f351ecae9c9daded1464fe2c49584d105be110))

## [2.5.0](https://github.com/edjchapman/claude-code-config/compare/2.4.0...2.5.0) (2026-12-03)


### Features

* **hooks:** forward iTerm2 status through the newer helper first ([#264](https://github.com/edjchapman/claude-code-config/issues/264)) ([37007fa](https://github.com/edjchapman/claude-code-config/commit/37007fad24d925cd48703ac3842708faa9cacebf))

## [2.4.0](https://github.com/edjchapman/claude-code-config/compare/2.3.0...2.4.0) (2026-12-02)


### Features

* **skills:** judge merged usage-review proposals and remind when a review is due ([#250](https://github.com/edjchapman/claude-code-config/issues/250)) ([c0e0d44](https://github.com/edjchapman/claude-code-config/commit/c0e0d44015c03e644cb01804745cee94302ea8a4))
* **skills:** open usage-review proposals as pull requests in an opted-in repo ([#248](https://github.com/edjchapman/claude-code-config/issues/248)) ([65cdf1b](https://github.com/edjchapman/claude-code-config/commit/65cdf1b77f503abb90ed371f052ee93fbbc26d14))

## [2.3.0](https://github.com/edjchapman/claude-code-config/compare/2.2.0...2.3.0) (2026-11-30)


### Features

* **skills:** prompt for a closing keyword in pull requests ([#239](https://github.com/edjchapman/claude-code-config/issues/239)) ([af15e02](https://github.com/edjchapman/claude-code-config/commit/af15e02d5245cfd8ad3a9cc576a4f6f14c8b38c7))


### Bug Fixes

* **hooks:** keep the Edit/Write nudge on Monitor commands ([#238](https://github.com/edjchapman/claude-code-config/issues/238)) ([ceb36c6](https://github.com/edjchapman/claude-code-config/commit/ceb36c6eb2f3a46ed0bcb90f3530934b52700339))

## [2.2.0](https://github.com/edjchapman/claude-code-config/compare/2.1.1...2.2.0) (2026-11-30)


### Features

* **hooks:** run the dangerous-command guard on skill-injected commands ([#220](https://github.com/edjchapman/claude-code-config/issues/220)) ([53ea32a](https://github.com/edjchapman/claude-code-config/commit/53ea32a7784523cbab14bd127cd2aa0fe0845cc0))


### Bug Fixes

* **hooks:** block root, system-dir and home deletes however the argument ends ([#236](https://github.com/edjchapman/claude-code-config/issues/236)) ([ae72d9c](https://github.com/edjchapman/claude-code-config/commit/ae72d9c419c0c35e426ef38debb323943b9731c2))

## [2.1.1](https://github.com/edjchapman/claude-code-config/compare/2.1.0...2.1.1) (2026-11-30)


### Bug Fixes

* **scripts:** derive setup-project help from the templates on disk ([#222](https://github.com/edjchapman/claude-code-config/issues/222)) ([3233a1a](https://github.com/edjchapman/claude-code-config/commit/3233a1a24500a0e4a8ed383e07a66584a52acf66))

## [2.1.0](https://github.com/edjchapman/claude-code-config/compare/2.0.0...2.1.0) (2026-11-25)


### Features

* **output-styles:** add wording rules, a turn report and fork options to Scannable ([#215](https://github.com/edjchapman/claude-code-config/issues/215)) ([d5e7708](https://github.com/edjchapman/claude-code-config/commit/d5e7708ffde64fedc22c0434bd60d427e378bf3e))


### Bug Fixes

* **output-styles:** raise Scannable's working-turn threshold ([#217](https://github.com/edjchapman/claude-code-config/issues/217)) ([3267d7c](https://github.com/edjchapman/claude-code-config/commit/3267d7cd6215508eabe76ecfa38fda9bb9fb3b9e))

## [2.0.0](https://github.com/edjchapman/claude-code-config/compare/1.27.0...2.0.0) (2026-11-25)


### ⚠ BREAKING CHANGES

* **skills:** prefix every skill with ccc- ([#213](https://github.com/edjchapman/claude-code-config/issues/213))

### Features

* **skills:** prefix every skill with ccc- ([#213](https://github.com/edjchapman/claude-code-config/issues/213)) ([b0379dd](https://github.com/edjchapman/claude-code-config/commit/b0379dd30c3bbb4ffb31e67ca10503c813d43edb))

## [1.27.0](https://github.com/edjchapman/claude-code-config/compare/1.26.0...1.27.0) (2026-11-25)


### Features

* **hooks:** add opt-in stop-check hook that verifies before Claude finishes ([#175](https://github.com/edjchapman/claude-code-config/issues/175)) ([e170c81](https://github.com/edjchapman/claude-code-config/commit/e170c812c26822f0c94c27fc5dbf8a436e9f97ba))
* **hooks:** fail closed when the dangerous-command guard cannot run ([#202](https://github.com/edjchapman/claude-code-config/issues/202)) ([dc06048](https://github.com/edjchapman/claude-code-config/commit/dc0604806478b1d7776b90a8b3ee120b2a3000bc))
* **hooks:** nudge shell file access and budget live plugin context ([#170](https://github.com/edjchapman/claude-code-config/issues/170)) ([a9d8bef](https://github.com/edjchapman/claude-code-config/commit/a9d8befb73b8e31639ae1d5047f87049170cf6b1))
* **hooks:** read the status line from stdin and drop duplicated session context ([#167](https://github.com/edjchapman/claude-code-config/issues/167)) ([1cf30e4](https://github.com/edjchapman/claude-code-config/commit/1cf30e44c7248373ac88827e90b2dea5112b5c7c))
* **scripts:** fail --check when a retired glossary term survives in a living doc ([#194](https://github.com/edjchapman/claude-code-config/issues/194)) ([d1a73f6](https://github.com/edjchapman/claude-code-config/commit/d1a73f6e3007397726e165615590eb70073b1afb))
* **scripts:** generate output-style catalogs and tie outputStyle to a shipped style ([#195](https://github.com/edjchapman/claude-code-config/issues/195)) ([f3f951e](https://github.com/edjchapman/claude-code-config/commit/f3f951e17d7a6ee1d8b1f555844ff3cc890711c8))
* **scripts:** record the commit a pinned plugin tag resolved to ([#193](https://github.com/edjchapman/claude-code-config/issues/193)) ([e4ce000](https://github.com/edjchapman/claude-code-config/commit/e4ce0003d0110f0bea9164a34f946e30b2b6029c))
* **settings:** raise Opus 5.5 effort and give depth-heavy agents high effort ([#174](https://github.com/edjchapman/claude-code-config/issues/174)) ([b454ef1](https://github.com/edjchapman/claude-code-config/commit/b454ef1b04d21752d35b0f45a3689895f21e3a52))
* **skills:** add the maintainer-only upstream-watch skill ([#190](https://github.com/edjchapman/claude-code-config/issues/190)) ([a1bb298](https://github.com/edjchapman/claude-code-config/commit/a1bb2981bb7d355ead0ba2b7d0e14803d62a0f05))
* **skills:** add the report-only usage-review skill and its signal script ([#186](https://github.com/edjchapman/claude-code-config/issues/186)) ([c77eced](https://github.com/edjchapman/claude-code-config/commit/c77eced1021a002fdb6e4fe4292a39f931ff9216))


### Bug Fixes

* **hooks:** keep the shell-file-access nudge off Monitor watches ([#197](https://github.com/edjchapman/claude-code-config/issues/197)) ([e34ca27](https://github.com/edjchapman/claude-code-config/commit/e34ca275adb51564d27f6b6578c7da41c2d4cd1d))
* **mkdocs-style:** break table-cell words only when they cannot fit ([#188](https://github.com/edjchapman/claude-code-config/issues/188)) ([b4f7551](https://github.com/edjchapman/claude-code-config/commit/b4f755157375b30830a8021992be5c4583aee71d))
* **pre-commit:** pin Node for the prettier hook ([#179](https://github.com/edjchapman/claude-code-config/issues/179)) ([4b3d0cb](https://github.com/edjchapman/claude-code-config/commit/4b3d0cbd62de71652ce0b85497de8e6202d2ccbe))
* **scripts:** catch the "Generated by Claude Code" footer in the attribution check ([#203](https://github.com/edjchapman/claude-code-config/issues/203)) ([b030cbe](https://github.com/edjchapman/claude-code-config/commit/b030cbe3a4828f62704eab6526040cb68ef9dbfa))
* **scripts:** match StopFailure's documented server_error, not overloaded ([#199](https://github.com/edjchapman/claude-code-config/issues/199)) ([9efd2e5](https://github.com/edjchapman/claude-code-config/commit/9efd2e5aab6e45744211bb4c9f54de662ea0f5c4))
* **scripts:** refuse to stamp a ref onto a different cached plugin version ([#192](https://github.com/edjchapman/claude-code-config/issues/192)) ([0da4b98](https://github.com/edjchapman/claude-code-config/commit/0da4b98a15e2aeb4b712a10c0c0aa36f4abad844))
* **scripts:** reject indented and duplicate frontmatter keys at parse time ([#191](https://github.com/edjchapman/claude-code-config/issues/191)) ([b67ff1d](https://github.com/edjchapman/claude-code-config/commit/b67ff1d5fe5c9e61672eefdaba728fc4f7e082df))
* **settings:** re-enable auto memory ([#171](https://github.com/edjchapman/claude-code-config/issues/171)) ([c0a64fb](https://github.com/edjchapman/claude-code-config/commit/c0a64fb435fec1244166f367e93d0773f57e207a))
* **tooling:** keep literal underscores in anchor-checker heading slugs ([#189](https://github.com/edjchapman/claude-code-config/issues/189)) ([3ec8c78](https://github.com/edjchapman/claude-code-config/commit/3ec8c7865f869b4b7e2038a35475216234b67366))


### Performance Improvements

* **hooks:** run this repo's stop-check tests in parallel ([#176](https://github.com/edjchapman/claude-code-config/issues/176)) ([2ec138a](https://github.com/edjchapman/claude-code-config/commit/2ec138ad9f300cebfb34a439c0cf850222e7decd))
* **settings:** auto-compact Opus 5.5 at 400k tokens ([#177](https://github.com/edjchapman/claude-code-config/issues/177)) ([19e08e2](https://github.com/edjchapman/claude-code-config/commit/19e08e25ae3638a702d6b749ec65725fb62c18a5))
* **settings:** tune Fable 5.2 and stop syncing claude.ai skills ([#178](https://github.com/edjchapman/claude-code-config/issues/178)) ([b80e89d](https://github.com/edjchapman/claude-code-config/commit/b80e89de7090bbd4890578916bbd17aa0b6dfed5))

## [1.26.0](https://github.com/edjchapman/claude-code-config/compare/1.25.0...1.26.0) (2026-09-24)


### Features

* **hooks:** own the iTerm2 status integration in hooks.json ([#166](https://github.com/edjchapman/claude-code-config/issues/166)) ([4240336](https://github.com/edjchapman/claude-code-config/commit/4240336bb1f1bd9f90259f59223c227d5e34a4f7))


### Bug Fixes

* **hooks:** stop dangerous-cmd-check matching heredoc bodies ([#165](https://github.com/edjchapman/claude-code-config/issues/165)) ([cd94cb8](https://github.com/edjchapman/claude-code-config/commit/cd94cb8b9e3e10c2647b040343cf24d2f1a6e84f))
* **scripts:** accept the vendored code-review description at a recorded size ([#160](https://github.com/edjchapman/claude-code-config/issues/160)) ([748f4ca](https://github.com/edjchapman/claude-code-config/commit/748f4ca9cd107fc595f1acb20368a9bda4137f66))

## [1.25.0](https://github.com/edjchapman/claude-code-config/compare/1.24.1...1.25.0) (2026-09-09)


### Features

* **generator:** enumerate from git, derive the event count, enforce wired coverage ([#157](https://github.com/edjchapman/claude-code-config/issues/157)) ([e7ffc7d](https://github.com/edjchapman/claude-code-config/commit/e7ffc7d78610d339583b043b6bc9af2e77f5b989))

## [1.24.1](https://github.com/edjchapman/claude-code-config/compare/1.24.0...1.24.1) (2026-09-09)


### Bug Fixes

* **plugins:** pin mattpocock-skills to tag v1.2.3, not a commit SHA ([#153](https://github.com/edjchapman/claude-code-config/issues/153)) ([024e576](https://github.com/edjchapman/claude-code-config/commit/024e5765dfdbd3dfd2ef7aa22bafb1147672a987))

## [1.24.0](https://github.com/edjchapman/claude-code-config/compare/1.23.0...1.24.0) (2026-09-03)


### Features

* **output-styles:** ship Scannable, an augmenting ADHD-friendly output style ([#150](https://github.com/edjchapman/claude-code-config/issues/150)) ([72a34c6](https://github.com/edjchapman/claude-code-config/commit/72a34c64f52f7e9624f1ab528fe079b04f4ca538))

## [1.23.0](https://github.com/edjchapman/claude-code-config/compare/1.22.0...1.23.0) (2026-08-25)


### Features

* **tooling:** let a project decline payload files via .tooling-ignore ([#141](https://github.com/edjchapman/claude-code-config/issues/141)) ([a7ba096](https://github.com/edjchapman/claude-code-config/commit/a7ba0963f0da0309bef1b6f1081495f2800848ff))

## [1.22.0](https://github.com/edjchapman/claude-code-config/compare/1.21.1...1.22.0) (2026-08-24)


### Features

* **skills:** add run-claude-code-config skill with a hook driver ([#138](https://github.com/edjchapman/claude-code-config/issues/138)) ([37f0497](https://github.com/edjchapman/claude-code-config/commit/37f04974310c7f8dab4dfd462ce5ec1848c3651c))

## [1.21.1](https://github.com/edjchapman/claude-code-config/compare/1.21.0...1.21.1) (2026-08-24)


### Bug Fixes

* **tooling:** stop excluding the vendored payload from lint/format ([#136](https://github.com/edjchapman/claude-code-config/issues/136)) ([1a98d90](https://github.com/edjchapman/claude-code-config/commit/1a98d9037996eb990ea920be1f2a89ab7db2e999))

## [1.21.0](https://github.com/edjchapman/claude-code-config/compare/1.20.0...1.21.0) (2026-08-24)


### Features

* **skills:** rewrite project-setup around invariants and an adaptive interview ([#134](https://github.com/edjchapman/claude-code-config/issues/134)) ([a2c21c6](https://github.com/edjchapman/claude-code-config/commit/a2c21c6b4780d66690c61e3ed88db584569f2d0a))

## [1.20.0](https://github.com/edjchapman/claude-code-config/compare/1.19.0...1.20.0) (2026-08-20)


### Features

* **scripts:** mirror settings.json into ~/.claude instead of symlinking ([#131](https://github.com/edjchapman/claude-code-config/issues/131)) ([7f1ba09](https://github.com/edjchapman/claude-code-config/commit/7f1ba09b347ed02f84e0da8232047f5eda587de2))

## [1.19.0](https://github.com/edjchapman/claude-code-config/compare/1.18.0...1.19.0) (2026-08-20)


### Features

* **scripts:** generate the doc catalogs and retire the drift checker ([#126](https://github.com/edjchapman/claude-code-config/issues/126)) ([12deba8](https://github.com/edjchapman/claude-code-config/commit/12deba8e9414229b860fbc92df7577f9f29c2551)), closes [#113](https://github.com/edjchapman/claude-code-config/issues/113) [#114](https://github.com/edjchapman/claude-code-config/issues/114) [#115](https://github.com/edjchapman/claude-code-config/issues/115) [#110](https://github.com/edjchapman/claude-code-config/issues/110)

## [1.18.0](https://github.com/edjchapman/claude-code-config/compare/1.17.0...1.18.0) (2026-08-20)


### Features

* **scripts:** guard settings.json top-level keys with an allowlist ([#124](https://github.com/edjchapman/claude-code-config/issues/124)) ([5533a00](https://github.com/edjchapman/claude-code-config/commit/5533a00f53d7c3e7e0a659e5ea37d439207cb16a))

## [1.17.0](https://github.com/edjchapman/claude-code-config/compare/1.16.0...1.17.0) (2026-08-20)


### Features

* **scripts:** add agent frontmatter contract validator ([#121](https://github.com/edjchapman/claude-code-config/issues/121)) ([43054cf](https://github.com/edjchapman/claude-code-config/commit/43054cf86df84c340030c2b415b5442502e8c282))

## [1.16.0](https://github.com/edjchapman/claude-code-config/compare/1.15.0...1.16.0) (2026-08-19)


### Features

* **scripts:** render README catalogs as generated regions ([#110](https://github.com/edjchapman/claude-code-config/issues/110)) ([#112](https://github.com/edjchapman/claude-code-config/issues/112)) ([#119](https://github.com/edjchapman/claude-code-config/issues/119)) ([3e3c687](https://github.com/edjchapman/claude-code-config/commit/3e3c6877230ce9ef61e98e3af974646d296b84dd))

## [1.15.0](https://github.com/edjchapman/claude-code-config/compare/1.14.0...1.15.0) (2026-08-19)


### Features

* **scripts:** hooks/hooks.json becomes the single source of truth ([#111](https://github.com/edjchapman/claude-code-config/issues/111)) ([#117](https://github.com/edjchapman/claude-code-config/issues/117)) ([0ad4a4f](https://github.com/edjchapman/claude-code-config/commit/0ad4a4fe0bdfc096af6f2bab872e78a403f2b728))

## [1.14.0](https://github.com/edjchapman/claude-code-config/compare/1.13.0...1.14.0) (2026-08-11)


### Features

* **settings:** disable session-URL attribution on commits and PRs ([#107](https://github.com/edjchapman/claude-code-config/issues/107)) ([0b7ba28](https://github.com/edjchapman/claude-code-config/commit/0b7ba28f556985385823e5f1e21c6850831c7292))

## [1.13.0](https://github.com/edjchapman/claude-code-config/compare/1.12.0...1.13.0) (2026-07-29)


### Features

* **hooks:** make compaction state survive via a PostCompact restore hook ([#95](https://github.com/edjchapman/claude-code-config/issues/95)) ([7c4255a](https://github.com/edjchapman/claude-code-config/commit/7c4255afd13778f9f149b3687071336292efcbd8))


### Bug Fixes

* **agents,skills:** polish frontmatter, descriptions, and exemplar docs ([#93](https://github.com/edjchapman/claude-code-config/issues/93)) ([c922054](https://github.com/edjchapman/claude-code-config/commit/c92205491230d2ac03af3bb12daf6204102c7878))
* **cli,scripts:** canonical allowedTools + repo-relative aliases + flag deprecated postgres MCP ([#96](https://github.com/edjchapman/claude-code-config/issues/96)) ([97f4a6c](https://github.com/edjchapman/claude-code-config/commit/97f4a6c6f66ad926302736ecc29e44a91754a66c))
* **hooks:** block wiping a system dir in dangerous-cmd-check (follow-up to [#89](https://github.com/edjchapman/claude-code-config/issues/89)) ([#98](https://github.com/edjchapman/claude-code-config/issues/98)) ([f963159](https://github.com/edjchapman/claude-code-config/commit/f96315982d2772b056d9947590db913ba68541f1))
* **hooks:** bound the failure log + timeout-guard the status line ([#94](https://github.com/edjchapman/claude-code-config/issues/94)) ([f266712](https://github.com/edjchapman/claude-code-config/commit/f266712362c2667d7bfa84c411f1e5c98db09bf1))
* **hooks:** read tool payloads from stdin, not unset CLAUDE_* env vars ([#89](https://github.com/edjchapman/claude-code-config/issues/89)) ([b455f23](https://github.com/edjchapman/claude-code-config/commit/b455f23373e6532b329a7740e01080f6d9c553da))
* **hooks:** sweep orphaned pre-compact snapshots in session-end cleanup ([#100](https://github.com/edjchapman/claude-code-config/issues/100)) ([3984efc](https://github.com/edjchapman/claude-code-config/commit/3984efce34b29cee9ff54bef5be1e0396108ca09))
* **settings:** harden template merge + tighten base.json permissions ([#91](https://github.com/edjchapman/claude-code-config/issues/91)) ([6dbee1f](https://github.com/edjchapman/claude-code-config/commit/6dbee1f091f5d86ef28ab8d917695f2d257c6bf7))

## [1.12.0](https://github.com/edjchapman/claude-code-config/compare/1.11.1...1.12.0) (2026-07-22)


### Features

* **agents:** read-only tool pool for plan-mode advisors ([#85](https://github.com/edjchapman/claude-code-config/issues/85)) ([fce5ac2](https://github.com/edjchapman/claude-code-config/commit/fce5ac2e3404745ded844120571be2ca7fd4a89d))
* **settings:** move personal model pin to the personal layer ([#84](https://github.com/edjchapman/claude-code-config/issues/84)) ([bc8d263](https://github.com/edjchapman/claude-code-config/commit/bc8d263d1c047ce880d7b73826744b0003b237f9))

## [1.11.1](https://github.com/edjchapman/claude-code-config/compare/1.11.0...1.11.1) (2026-07-21)


### Bug Fixes

* **scripts:** filter check-mode MCP comparison to existing templates ([#77](https://github.com/edjchapman/claude-code-config/issues/77)) ([8dee2a2](https://github.com/edjchapman/claude-code-config/commit/8dee2a2e0f82dec746d25e03350cd98021cb2a81))

## [1.11.0](https://github.com/edjchapman/claude-code-config/compare/1.10.0...1.11.0) (2026-07-16)


### Features

* **mkdocs:** style layer v2 — dark-palette warm rewrite, WCAG fixes, reading polish ([#69](https://github.com/edjchapman/claude-code-config/issues/69)) ([630df3e](https://github.com/edjchapman/claude-code-config/commit/630df3e20fa6e606db4b2b10a5743eb621f5b762))


### Bug Fixes

* **mkdocs:** style layer v3 — repair mobile block against Material defaults + espresso dark surfaces ([#71](https://github.com/edjchapman/claude-code-config/issues/71)) ([6969dae](https://github.com/edjchapman/claude-code-config/commit/6969dae3816175c258f7738a75fad2d56bef66db))
* **plugin:** add marketplace manifest so /plugin marketplace add resolves ([#72](https://github.com/edjchapman/claude-code-config/issues/72)) ([d5ed8ed](https://github.com/edjchapman/claude-code-config/commit/d5ed8ede425a9541b01702b286341f162acb81af))
* **scripts:** enumerate primitives via git ls-files in docs-drift check ([#74](https://github.com/edjchapman/claude-code-config/issues/74)) ([7ac0325](https://github.com/edjchapman/claude-code-config/commit/7ac032532c521ebba5cc88cbb2afc252cdf3e7fb))

## [1.10.0](https://github.com/edjchapman/claude-code-config/compare/1.9.0...1.10.0) (2026-07-15)


### Features

* **hooks:** desktop notification when Claude needs attention ([#66](https://github.com/edjchapman/claude-code-config/issues/66)) ([1919b09](https://github.com/edjchapman/claude-code-config/commit/1919b09a00b5b123b30b7064f5e673fc8e68dd7d))


### Bug Fixes

* **scripts:** dedupe git-context and merge helpers, harden hooks, tighten validators ([#65](https://github.com/edjchapman/claude-code-config/issues/65)) ([a349653](https://github.com/edjchapman/claude-code-config/commit/a349653642222a99fa2e1f315484ff4b82bc94cb))

## [1.9.0](https://github.com/edjchapman/claude-code-config/compare/1.8.1...1.9.0) (2026-07-14)


### Features

* **tooling:** add shared MkDocs style layer + /mkdocs-style skill ([#57](https://github.com/edjchapman/claude-code-config/issues/57)) ([7acd8e0](https://github.com/edjchapman/claude-code-config/commit/7acd8e0a202912c0ee89322faa295420c3e073fe))

## [1.8.1](https://github.com/edjchapman/claude-code-config/compare/1.8.0...1.8.1) (2026-07-09)


### Bug Fixes

* **skills:** retire the remaining --notion flags (status, pr, refinement) ([#54](https://github.com/edjchapman/claude-code-config/issues/54)) ([c441c2a](https://github.com/edjchapman/claude-code-config/commit/c441c2a58f00eaebb6802413da6702c8282db7e5))

## [1.8.0](https://github.com/edjchapman/claude-code-config/compare/1.7.0...1.8.0) (2026-07-09)


### Features

* modernization sweep — prompt hooks, skills migration, scheduled routines, agent memory ([#50](https://github.com/edjchapman/claude-code-config/issues/50)) ([95fda71](https://github.com/edjchapman/claude-code-config/commit/95fda71db9045eef3e30dbac5e60d4c610520f93))

## [1.7.0](https://github.com/edjchapman/claude-code-config/compare/1.6.0...1.7.0) (2026-06-26)


### Features

* **templates:** add AWS IaC MCP + permission template ([#37](https://github.com/edjchapman/claude-code-config/issues/37)) ([ffc46c8](https://github.com/edjchapman/claude-code-config/commit/ffc46c8e801e00b5a1d368f67e65cafabf6539f2))

## [1.6.0](https://github.com/edjchapman/claude-code-config/compare/1.5.0...1.6.0) (2026-06-25)


### Features

* **tooling:** add Claude-on-web bootstrap to the --tooling payload ([#38](https://github.com/edjchapman/claude-code-config/issues/38)) ([aa21d1f](https://github.com/edjchapman/claude-code-config/commit/aa21d1f9adac8f6e6030b1895969a40d00a125ef))

## [1.5.0](https://github.com/edjchapman/claude-code-config/compare/1.4.0...1.5.0) (2026-06-25)


### Features

* **scripts:** add setup-project --tooling to vendor a project quality-gate layer ([#33](https://github.com/edjchapman/claude-code-config/issues/33)) ([220082d](https://github.com/edjchapman/claude-code-config/commit/220082d7f339ab80bf81c3d5fe314c2309392012))
* **settings:** disable Claude git attribution on commits and PRs ([#35](https://github.com/edjchapman/claude-code-config/issues/35)) ([f9b3147](https://github.com/edjchapman/claude-code-config/commit/f9b3147cee69813615f547afd6d35a38b77f8190))


### Bug Fixes

* **tooling:** address code-review follow-ups for setup-project --tooling ([#34](https://github.com/edjchapman/claude-code-config/issues/34)) ([d23aa54](https://github.com/edjchapman/claude-code-config/commit/d23aa54a422cb77ac910c84d2b7fa8a4fd0a4cca))

## [1.4.0](https://github.com/edjchapman/claude-code-config/compare/1.3.0...1.4.0) (2026-06-17)


### Features

* **home:** add global CLAUDE.md and symlink it from ~/.claude/ ([34cb72e](https://github.com/edjchapman/claude-code-config/commit/34cb72e394cca2c6ca1611e8ec4febf4e827038e))

## [1.3.0](https://github.com/edjchapman/claude-code-config/compare/1.2.0...1.3.0) (2026-06-06)


### Features

* add repo housekeeping (templates, pre-commit, CI lints, release-please) ([#14](https://github.com/edjchapman/claude-code-config/issues/14)) ([411dce5](https://github.com/edjchapman/claude-code-config/commit/411dce5bcc0f045a84848e1fb3b8a30753127754))
* **commands:** add /status, --notion flag, session-end logging ([#15](https://github.com/edjchapman/claude-code-config/issues/15)) ([5c943df](https://github.com/edjchapman/claude-code-config/commit/5c943df624cbe22fa7dcc8b708576545606be988))
* modernize config (WS3-WS7) — skills migration, new settings, MCP parity, plugin packaging ([#13](https://github.com/edjchapman/claude-code-config/issues/13)) ([765f2d4](https://github.com/edjchapman/claude-code-config/commit/765f2d42cfec4ab882154c0c88cd085f6b242b2c))


### Bug Fixes

* **ci:** exclude auto-generated CHANGELOG.md from markdownlint ([#26](https://github.com/edjchapman/claude-code-config/issues/26)) ([f3265f8](https://github.com/edjchapman/claude-code-config/commit/f3265f8445b7d109839d20cb7f77d675a48e7710))
* **ci:** exclude CHANGELOG.md via markdownlint-cli2 globs negation ([#27](https://github.com/edjchapman/claude-code-config/issues/27)) ([a2ea73f](https://github.com/edjchapman/claude-code-config/commit/a2ea73ff36678f789b0f0295a103aca259ac2e60))
* **release-please:** align manifest with actual release history (1.2.0) ([#23](https://github.com/edjchapman/claude-code-config/issues/23)) ([e620767](https://github.com/edjchapman/claude-code-config/commit/e620767fe0641eb44981b05892345f5b30cea2ee))
