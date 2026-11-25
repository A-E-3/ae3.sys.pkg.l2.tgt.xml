# MAGIC.md — ae3.sys.pkg.l2.tgt.xml

## A second checkout of this repo holds the uncorrected text (measured 2026-11-04)

`/Volumes/ws-2017/myx-work/source/ae3/ae3.sys.pkg.l2.tgt.xml/` is a checkout of this same repo at the
same `HEAD` (`c86495a`). Its `MAGIC.md` is the committed 669-line version, while this one carries
uncommitted corrections and is longer. `MAGIC.md` is the only dirty path on this side.

- A correction recorded here and uncommitted does not exist there.
- The 2026-09-01 `show.xsl.tpl` entry below scopes its approved fix to this checkout, and names that
  one as not the target. That sentence exists only in this copy.

## For keeper-ae3 / magic-tester

`java/ru/myx/ae3/l2/xml/` holds the XML/XHTML render targets: `WebContextXml` (the historic
explicit-`___output=xml` handler, always `TargetMode.CLONE`, raw/unrendered by design),
`WebContextXmlXhtml` (unconditional server-side-XSLT-rendered `application/xhtml+xml`, ignoring
Accept) and `WebContextXmlAutoDetect` (the same server-side render, but Accept-gated — falls back
to `WebContextXml`'s raw reply when the client didn't ask for `application/xhtml+xml`), plus
`XslServerRender` (package-private, shared server-side XSLT rendering used by both subclasses).

**Raw versus enriched `text/xml`.** `WebContextXml.onNest` in `CLONE` mode runs the skin chain's
layout walk, which produces the `{layout:"xml", xsl, content}` reply with the `xml-stylesheet`
processing instruction. With `___output=text/xml` the walk is skipped and the reply is the raw
`Xml.toXmlBinary` body. `___output=xml` still walks. `WebContextXmlAutoDetect` (`CLONE_SKINNED`) is
reached at tier 3 for an xhtml `Accept`, where `XslServerRender.acceptsXhtml` then gates rendering —
`xhtml.json` registers no `contentTypes` entry, but `xslt-xhtml-detect.json` registers
`contentTypes: ["application/xhtml+xml"]` at `priority: 1.0` for this same class, so tier 3's
content-type match resolves it directly. `WebContextXmlXhtml` stays reachable through explicit
`___output=xhtml` (tier 1) or the `.xhtml` extension (tier 2), neither of which this gate covers.
Tier 4 has no registration left: `c86495a` renamed `auto-detect.json` to `xslt-xhtml-detect.json` and
dropped its `extensions: ["*", "auto-detect"]`, so the wildcard keyword matches nothing.

**`WebContextXmlXhtml`/`WebContextXmlAutoDetect` and their `xhtml.json`/`xslt-xhtml-detect.json` wiring
are already-committed, pre-existing infrastructure, not new work from any current epic** —
`git log --oneline`: `1253122` "first attempts to render XSLT server-side", `324c3a2` "WebContextXml
moved in from i3.web; register xml/xhtml/auto-detect via JSON", `c86495a` "XML+XSL -> HTML, updated"
for the rename.
`ae3-packages/ae3.sys.l2.tgt.xml/settings/system/l3/targets/{xhtml,xslt-xhtml-detect}.json` carry no
uncommitted changes — any request whose Accept header carries `application/xhtml+xml` already
reaches `WebContextXmlAutoDetect.getResultReply()` in this working tree today, independent of the
`WebContextType` dispatch-race fix (see `ae3.sys.pkg.i3.web`'s own MAGIC.md) — neither design
considered for that fix touches either descriptor.

The real uncommitted work on top of that already-landed foundation is confined to 4 files
(`git diff --stat`: 278 insertions across `WebContextXml.java`, `WebContextXmlAutoDetect.java`,
`WebContextXmlXhtml.java`, `XslServerRender.java`): `XslServerRender`'s `RenderException` loud-fail
behavior throughout, `WebContextXmlXhtml`'s styled-AE3-error-template fallback on render failure,
`WebContextXmlAutoDetect`'s Accept-gated upgrade with its silent-degrade-on-failure preserved by
design, and `WebContextXml`'s own new constructor seam (below).

**`WebContextXml`'s public two-argument constructor is unchanged; a new package-visible
three-argument constructor is the real addition** (`WebContextXml.java:28-40`): the public
constructor now delegates to it with `TargetMode.CLONE` (its own resolved behavior —
`TargetMode.CLONE`, same `query` assignment — is byte-for-byte unchanged), while
`WebContextXmlXhtml` and `WebContextXmlAutoDetect` call the package-visible constructor directly
with `TargetMode.CLONE_SKINNED` instead, to get the skin-driven walk their own `getResultReply()`
implementations rely on (so a nested `data-view` layout gets reduced to the `xml`+`xsl` sentinel
both subclasses look for). Additive and behavior-preserving — no existing caller's behavior
changed.

`XslServerRender.acceptsXhtml`
(`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/java/ru/myx/ae3/l2/xml/XslServerRender.java:194-198`)
gates on the shared
`MimeType.SMT_APPLICATION_XHTML_XML` constant (`ae3.sdk`), matched as a substring of the `Accept`
header — a bare `*/*` doesn't contain it, so even a
request that does reach `WebContextXmlAutoDetect` (AE3's own tier-3 content-type descriptor, see
`ae3.sys.pkg.i3.web`'s own MAGIC.md) falls through to `WebContextXml`'s raw reply for that reason
alone, byte-identical to plain `WebContextXml`'s own output despite being a different class.

`show.xsl.tpl` (owned by `keeper-acm`, permanently off-limits to edit) fails to compile under the
JDK's bundled XSLTC on a union-of-filter-expressions XPath idiom — confirmed live: an
`Accept: application/xhtml+xml` request against `WebContextXmlXhtml` returns a real `500`
(`"Server-side XHTML render failed"`, `WebContextXmlXhtml.java:66-78`'s styled-AE3-error-template
recovery path). Three not-yet-decided options for working around this without touching
`show.xsl.tpl` itself: ship the dispatch-race fix alone for now (ordinary pages keep serving raw
XML), an in-memory XSLT text respelling inside `XslServerRender`'s own code before compiling (not
yet designed), or a JVM-wide `TransformerFactory` engine swap (e.g. Saxon — no such jar exists in
this workspace today).

**`show.xsl.tpl`'s own compile failure poisons all four `skin-standard-xml` templates at once, live
— confirmed 2026-08-26, not previously known.** `XslServerRender.transform` (`XslServerRender.java:70`)
looks up a compiled `Templates` object via `xslTemplates.get()`
(`SupplierVfsFolderXslTemplatesCached`, `ae3.sys.pkg.base`'s own
`java/ru/myx/ae3/util/fn/SupplierVfsFolderXslTemplatesCached.java`), keyed by the requested `xsl`
file name. That cache is built eagerly and all-at-once: `SupplierVfsFolderMapCached.checkReload`
(`ae3.sys.pkg.base`, same package) iterates every `*.xsl.tpl` file in `skin-standard-xml` in one
pass and calls `runDescriptorMapper` (which strips the ACM.TPL bookend and compiles via XSLTC) on
each in turn — with no per-file try/catch. `show.xsl.tpl`'s own known `TransformerConfigurationException`
(union-of-filter-expressions XPath idiom, see below) is thrown from inside that loop and propagates
straight out of the whole `.get()` call, uncaught, for **every** key — so a request naming
`showState.xsl` (independently confirmed XSLTC-compile-clean, see the XSLTC compile test below)
fails exactly the same way as one naming `show.xsl` itself, purely because `show.xsl.tpl` is present
in the same scanned folder. Confirmed against real log output (`XML-XSL:EXCEPTION` entries under
`path.private/logs/default/`, `ru.myx.ae3.properties.log.level=DEBUG`): a request for
`showState.xsl` logs the identical `show.xsl.tpl` stack trace
(`FilterExpr.typeCheck`/`UnionPathExpr.typeCheck`/`TypeCheckError`) as a request for `show.xsl`
itself. **Positive-control proof, not just inference**: the exact same test page (`magic-tester`'s
`ae3-test-render-ok.local`, `xsl: showState.xsl`) renders a real, correct, visibly-different
`application/xhtml+xml` body once `show.xsl.tpl` alone is excluded from the scanned folder (a
read-only overlay change in an isolated test copy — the real file on disk is never touched) — proving
the render mechanism itself, and `showState.xsl` itself, both work; only `show.xsl.tpl`'s own
presence in the shared scan blocks them. `SupplierMapAbstractCached.get()`
(`ae3.sys.pkg.base/java/ru/myx/ae3/util/fn/SupplierMapAbstractCached.java:33-78`) re-attempts this
same all-or-nothing scan on every request more than 2.5s apart (`this.lastDate + 2500L`), so this is
a stable, reproducible characteristic of the current tree, not a one-off caching artifact. Full probe
methodology and results: `unit-test/magic-tester/README.md`; dispatch-level (as opposed to
render-level) confirmation: `ae3.sys.pkg.i3.web`'s own MAGIC.md.

**The `<%FINAL%>`/`<%FORMAT%>` ACM.TPL bookend's real, limited hand-strip shortcut** (2026-08-26,
`skin-standard-xml/*.xsl.tpl`, confirmed via the standalone `.tpl`-render harness — technique in
`keeper-ae3.armed.md`'s own Domain knowledge): the four skin `.xsl.tpl` files here carry exactly
one dynamic TPL construct each, a bookend at top/bottom, in two distinct shapes —
`showAuth.xsl.tpl`/`showState.xsl.tpl` carry `<%FINAL: 'text/xml' %>` ... `<%/FINAL%>` only;
`show.xsl.tpl`/`layout.xsl.tpl` carry `<%FINAL: 'text/xml' %><%FORMAT: 'xml' %>` ...
`<%/FORMAT%><%/FINAL%>`. Only the `FINAL`-only shape is a safe hand-strip: real harness-rendered
output for `showAuth.xsl.tpl`/`showState.xsl.tpl` is byte-for-byte identical to literally deleting
the bookend markers and leaving the rest untouched (confirmed via `diff`, zero differences). The
`FINAL`+`FORMAT:'xml'` shape is **not** a passthrough — `FORMAT:'xml'` genuinely re-parses the
content as XML and re-serializes it, collapsing insignificant whitespace between tags (a verbatim
text run, e.g. an embedded `<script>` block, keeps its own original line breaks) — real rendered
output is substantially smaller than a naive bookend-strip: `show.xsl.tpl` 105,228 naive-stripped
bytes vs. 91,253 real-rendered bytes; `layout.xsl.tpl` ~4,037 vs. 3,701. This does not change the
XSLTC finding two paragraphs above: the human-owner independently re-ran the real harness-rendered
`show.rendered.xml`/`layout.xsl.tpl.rendered` through the same XSLTC compile check —
`show.rendered.xml` still fails with the identical failure signature (same `cellColumn/@id`
union-of-filter-expressions, same `FilterExpr.typeCheck`/`UnionPathExpr.typeCheck` chain),
`layout.xsl.tpl.rendered` compiles clean — so "only `show.xsl.tpl` fails" still holds; a naive
bookend-strip of `show.xsl.tpl` alone would have gotten the same pass/fail conclusion by luck, not
by using the real rendered text.

**Option (b) (in-memory XSLT respelling) design+proof pass, 2026-08-26 — a per-site respelling was
found and validated, but a second, unresolved XSLTC internal bug blocks a full compile.** Two more
union-of-filter-expressions sites exist beyond the two originally documented (`show.xsl.tpl` raw
lines 490, 1092), masked only by XSLTC's fail-fast typeCheck. A respelling idiom (split the union
into an `xsl:choose`/`xsl:when` or `xsl:if`-guarded branch pair, never bracket-filtering the
context variable itself) compiles clean per-site in isolation, but fixing the two sites that share
the `list` named template together triggers a separate, spurious `Variable or parameter
'parentInputValue' is undefined` XSLTC failure on an untouched, pre-existing reference — most
likely a per-compiled-method XSLTC resource limit, not a wording problem. No compiling whole-file
candidate reached this pass; the human-owner's own browser-equivalence acceptance criterion was
therefore not attempted. Full detail, isolation steps, and harness:
`ae3-interfaces.backlog.md`'s own `Context Facts`/`Context Gaps` (the show.xsl.tpl-handling
`INQUIRY` item), not duplicated here.

**Phase 0 live-verification of `MakeDataViewReplyFn.js`'s `?___output=pdf|txt|html|xls`
reductions, 2026-08-26 — `txt`/`html` confirmed working end-to-end; `pdf`/`xls` both fail, root
causes traced into their own repos (`ae3.sys.pkg.l2.tgt.pdf`/`ae3.sys.pkg.l2.tgt.xls` own
`MAGIC.md`), neither touched.** New test page (`unit-test/magic-tester/testpages/`:
`RenderDataViewShare.js` + `ae3-test-dataview.local.json`) calls the real
`MakeDataViewReplyFn.js` with a real `{fields,values}` layout (one plain field, one
`variant:"link"` field). Full detail: `ae3-interfaces.backlog.md`'s own `Context Facts`.

**Saxon-HE engine swap landed (2026-08-27) — `show.xsl.tpl` now compiles; a real Saxon
serializer-escaping defect found and fixed in the same pass, Java-only, `show.xsl.tpl` untouched.**
The JVM-wide `TransformerFactory` engine swap the paragraph above flagged as an undesigned option is
now real: `ae3.pkg.lib.util.saxon-he/jars/Saxon-HE-9.8.0-15.jar` is vendored, and new class
`java/ru/myx/ae3/l2/xml/SupplierVfsFolderXslTemplatesCachedSaxon.java` compiles `*.xsl.tpl` templates
with `new net.sf.saxon.TransformerFactoryImpl()` instead of the JDK's bundled XSLTC (XSLTC's static
type-checker cannot compile `show.xsl.tpl`'s union-of-filter-expressions XPath idiom; Saxon can).
`XslServerRender` now looks up `Templates` from that class. `show.xsl.tpl` itself is never modified —
only which engine compiles the same unmodified stylesheet text.

**`SupplierVfsFolderXslTemplatesCachedSaxon` uses Saxon's native s9api (`Processor`/
`XsltCompiler`), not the JAXP `TransformerFactory`/`Templates` pair used elsewhere, and is
deliberately the only Saxon-dependent class in this package.** s9api is what lets
`XslServerRender` build its `SerializerXhtmlDisableEscapingNeutralizing`/character-map pipeline at
transform time. The Saxon dependency stays local to `ru.myx.ae3.l2.xml` rather than touching the
shared, generic `ru.myx.ae3.util.fn.SupplierVfsFolderXslTemplatesCached` (JDK XSLTC, used
elsewhere) or any other `TransformerFactory` call site (e.g. acm-base-sdk's
`AcmXsltLanguageImpl`, a separate, untouched mechanism).

A real human-owner-mandated equivalence proof (real captured production XML, the same regenerated
stylesheet, Saxon output vs. `xsltproc`/libxslt as a disclosed real-Safari-automation substitute)
found one substantive divergence, not cosmetic: inside inline `<script>` blocks, Saxon emitted
`&amp;` where libxslt (and this stylesheet's own 20+ years of real-browser rendering) emit a bare,
unescaped `&` — `show.xsl.tpl:176`'s `'&amp;'` JS string literal is itself just an XML-escaped
single `&` character in the .tpl source, meant to reach the browser unescaped. Root-caused by reading
Saxon-HE 9.8.0-15's own shipped sources
(`ae3.pkg.lib.util.saxon-he/incoming/saxon-he-9.8.0-15-sources.jar`): `net.sf.saxon.serialize.HTMLEmitter`
(base of both `HTML40Emitter`/`HTML50Emitter`) decides whether text is inside a
`<script>`/`<style>` element - and therefore must be serialized unescaped, per the "html" output
method's own CDATA-content-model rule for those two elements - via a hardcoded
`elemName.hasURI("")` check, never accounting for the XHTML namespace, unlike the same base class's
own namespace-aware `isHTMLElement(NodeName)` (already `uri.equals("") || uri.equals(XHTML)` in
`HTML50Emitter`, used only for void-element handling). `show.xsl.tpl`'s root output element declares
`xmlns="http://www.w3.org/1999/xhtml"`, so every literal `<script>`/`<style>` element it emits
carries that namespace, not the empty one - so Saxon's own script/style CDATA-passthrough never
fired for this stylesheet at all.

Fixed in Java only, via Saxon's own documented per-`Configuration` extension point -
`SerializerFactory.newHTMLEmitter(Properties)`'s own javadoc: "This method exists so that it can be
overridden in a subclass." New class `SerializerFactoryHtmlScriptStyleFix.java` subclasses
`net.sf.saxon.lib.SerializerFactory`, returning a small subclass of whichever stock HTML4/HTML5
emitter Saxon would otherwise have picked (same `html-version` dispatch logic the stock method
itself uses) that re-tracks script/style nesting depth itself, triggered by local element name only
(case-insensitive, matching by name the same way every stock HTMLEmitter already does) — not gated
on namespace URI at all, since this class's only caller exists solely to render skin-standard-xml's
own XHTML-namespaced `.xsl.tpl` stylesheets. `SupplierVfsFolderXslTemplatesCachedSaxon`'s
`transformerFactory` field init now runs this registration
(`configuration.setSerializerFactory(new SerializerFactoryHtmlScriptStyleFix(configuration))`)
before any template gets compiled. The stock emitter's own `isHTMLElement()`/empty-tag handling is
untouched - this only changes which text gets Saxon's `DISABLE_ESCAPING` receiver option.

Re-verified against the same real captured-XML equivalence harness (byte-diffed, not asserted): the
`'&amp;'` → `'&'` divergence is gone, matching libxslt's own output exactly at that token, and a
full-document diff shows zero other `&amp;amp;`/double-escape artifacts anywhere. Only the two
already-accepted cosmetic categories remain (root-element namespace-attribute declaration order;
the first `<meta>`'s self-close style — libxslt leaves it void, Saxon still writes `</meta>` there,
unrelated to this fix and pre-existing either way), plus a separate, pre-existing, unrelated
`generate-id()` numbering divergence between Saxon's and libxslt's own internal id-generation
algorithms (confirmed present in the pre-fix output too — not introduced or touched by this change,
and implementation-defined per the XSLT spec, not a real bug).

**CORRECTION (2026-08-27, later same night) — the equivalence-vs-libxslt framing above was the
wrong acceptance criterion; `SerializerFactoryHtmlScriptStyleFix` reverted, real bug was live and
has since been fixed.** A live real-browser reproduction (`curl` with Safari's own real Accept
header, `application/xhtml+xml` response) found Safari's strict XML parser rejecting the response:
`xmlParseEntityRef: no name`, at the exact `'&'` token the equivalence pass above had accepted as
"fixed." Root cause of the *acceptance criterion*, not the code: libxslt/xsltproc was used as a
disclosed stand-in for a real browser's client-side XSLT engine, and its raw, unescaped `&`
HTML-output-method behavior is only valid when the actual result is served/parsed as `text/html`.
This server serves `WebContextXmlXhtml`'s output as `application/xhtml+xml`, which real browsers
parse as strict XML — where a bare `&` in character data is illegal unless escaped (`&amp;`) or
CDATA-wrapped. Saxon's *pre-fix* default behavior (plain `&amp;`) was already correct XML for this
content-type; `SerializerFactoryHtmlScriptStyleFix`'s CDATA-style zero-escaping made it invalid.

Fixed by reverting: `SupplierVfsFolderXslTemplatesCachedSaxon`'s static init now uses plain `new
TransformerFactoryImpl()` again, no custom `SerializerFactory`. `SerializerFactoryHtmlScriptStyleFix.java`
is unreferenced (left in place, not deleted — file removal was denied by the executing agent's
sandbox; harmless as dead code, nothing on the classpath calls it). No stylesheet change, same as
the original fix's own scoping.

Re-verified for real, three ways:
1. Standalone stock-Saxon harness (no custom `SerializerFactory`) against the real, current
   `show.xsl.tpl` and real captured production XML: `'&amp;'` (single-escaped, correct) — not `'&'`,
   not `'&amp;amp;'`.
2. Live server, real established tooling (`unit-test/magic-tester/verify-ae3-web-dispatch.test.sh`, both
   projects freshly recompiled into their real `bin/` — the ad hoc scratch scripts used earlier that
   night were retired in favor of this), targeting `Host: ae3.local` (the real production alias, not
   a synthetic testpage — `ae3.myx.nz.json` is itself just `{"type":"alias","alias":"ae3.local"}`),
   probed with the real Safari Accept header
   (`text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8`): `200`,
   `application/xhtml+xml; charset=UTF-8`, and the response body verified well-formed by both
   `xmllint --noout` and Python's `xml.etree.ElementTree` (status code alone is not sufficient
   evidence on this server — it returns real HTTP 200 even for its own internal error/message
   pages, so content was checked directly).
3. A second, isolated CDATA case: `show.xsl.tpl` has at least two different authoring shapes for
   literal script content — plain escaped-source text nodes (this bug's own reproduction, the
   `doConfirm` ternary) and `<script><![CDATA[...]]>` blocks with genuinely raw, unescaped `&&`/`<`
   in the `.tpl` source itself (e.g. the `Effects.Busy && new Effects.Busy(target)` block, not
   reachable through the welcome/index page this fix's other verification used) — output method is
   plain `method="html"`, no `cdata-section-elements`, so Saxon flattens CDATA content into an
   ordinary text node before serializing either way. A minimal isolated stylesheet reproducing that
   exact shape (XHTML-namespaced `<script><![CDATA[...&&...]]></script>`, `output method="html"`,
   stock Saxon) confirmed the same correct behavior: `&amp;&amp;` on output, well-formed. The fix is
   global at the serializer level (removes the broken override entirely) — no per-instance/per-line
   fix was needed once the wrong override was gone.

`unit-test/magic-tester/verify-ae3-web-dispatch.test.sh` itself gained two small, permanent fixes as
part of this pass (both real gaps the Saxon-HE engine-swap epic had left in this shared tooling, not
scoped to this one bug): its `build_classpath` was missing the Saxon-HE jar entirely (every
render would have thrown `NoClassDefFoundError` for `net.sf.saxon.TransformerFactoryImpl` before
this), and it now merges `ae3.sys.pkg.l2.tgt.xml`'s own live `resources/skin/*` on top of
`AE3_AXIOM_DIR`'s packaged copy (which goes stale between axiom rebuilds — the `itemZoom` static
error this same MAGIC.md documented elsewhere was reproduced live via this exact staleness before
the overlay fix landed). `merge_dir_entries` also switched `ln -sf` → `ln -sfn` (matching the
reasoning the retired `verify-show-xsl-fix-live.sh` scratch script already carried in its own
comment) so a directory-shaped merge entry actually replaces on collision instead of nesting.

**The `data-table`/`data-form`/`data-view` layout names never reach `show.xsl.tpl` literally — a
JS-level rename happens first, confirmed by reading the transformation helpers.**
`/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml/helper/Make*ReplyFn.js` rewrites `attributes.layout`
before producing XML: `MakeDataTableReplyFn.js:70` sets it to `"list"` (content wrapped in
`<list>`, or the reply's own `layout.rootName`, with `<columns>`/`<item>` children),
`MakeDataFormReplyFn.js:49` sets it to `"form"`, `MakeDataViewReplyFn.js:46` sets it to `"view"`;
`MakeSelectViewReplyFn.js:47` (`"select-view"`) and `MakeSequenceReplyFn.js:46` (`"sequence"`)
leave the name unchanged. Every one of these replies is then served with
`xsl: "/!/skin/skin-standard-xml/show.xsl"` — so this stylesheet's own
`*[@layout='list'|'form'|'view'|'select-view'|'sequence'|'formatted'|'rows'|'message']` templates
are the real rendering path for every `data-*` layout a caller (e.g. NDSS) sends. Grepping this
stylesheet for the literal string `"data-table"`/`"data-form"`/`"data-view"` will never match —
those names only ever exist on the JS-reply side, before this rename runs.

Corrected 2026-11-24 by `keeper-ae3`: the four line numbers in the paragraph above were wrong. `attributes.layout` is assigned at `MakeDataTableReplyFn.js:70`, `MakeDataFormReplyFn.js:49`, `MakeSelectViewReplyFn.js:47` and `MakeSequenceReplyFn.js:46`, and each recorded figure — `:72`, `:51`, `:49` and `:48` — is the second line below its assignment. The `MakeDataViewReplyFn.js:46` figure and the five `xsl` lines were re-read and hold. The helper path above resolves only inside a packages folder. One is `/Volumes/workspace/myx/ae3-share/ae3-distro/common/packages-all/`, whose 21 files in that folder are identical to `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml/helper/`'s.

**Open, unresolved: a genuinely invalid nested test-content shape triggers unbounded recursive
template expansion and a real `OutOfMemoryError`; root cause not fully isolated.** Building test
content to exercise `show.xsl.tpl` (isolated to a test-only copy of the stylesheet — production
`show.xsl.tpl` never touched) produced a live `java.lang.OutOfMemoryError: Java heap space` from
unbounded recursion (`NamedTemplate.expand → CallTemplate.process → Choose.processLeavingTail →
Block.processLeavingTail → NamedTemplate.expand → ...`). Two contributing causes were found and
removed from the test content: nesting a full `<status layout="view">` root element inside an
unrelated table row's arbitrary child content (the generic `*[@layout='view']` template, line
~2153, has no apparent depth guard against this shape); and using bare
`<row><cell>...</cell></row>` children for a field's `variant="rows"` value, which collides with
the same tag names (`row`) used by a real top-level table structure elsewhere in the same document
(plausible template-matching ambiguity, not fully confirmed). **After removing both, a reduced
test — only scalar/text/date/geo field variants, no table, no `rows`-variant — still hung/OOM'd.**
Root cause for this remaining case is not isolated; this stays a genuinely open item, not resolved.
Next step, not yet performed: check whether the fabricated `select`/`map`/`sequence`/`list`
field-variant child shapes used in that test content (invented without checking real templates
first) match what this stylesheet's own named templates for those variants actually expect — the
real shapes for `sequence` etc. are now knowable from `MakeSequenceReplyFn.js` (see the
`data-*`-to-layout-name rename note above) and should be checked against `show.xsl.tpl`'s own
`sequence`/`select`/`map`/`list` named templates before assuming a fix.

**A second, real Saxon serializer-escaping defect found and fixed (2026-08-30), separate from the
script/style CDATA issue above.** Saxon-HE's `net.sf.saxon.serialize.HTMLEmitter` (base of
`HTML40Emitter`/`HTML50Emitter`) unconditionally serializes character U+00A0 (NO-BREAK SPACE) as
the literal named entity `&nbsp;` — hardcoded in `HTMLEmitter#writeEscape(CharSequence, boolean)`
(`else if (c == 160) { writer.write("&nbsp;"); }`). Confirmed by reading Saxon-HE 9.8.0-15's own
shipped sources (`ae3.pkg.lib.util.saxon-he/incoming/saxon-he-9.8.0-15-sources.jar`,
`net/sf/saxon/serialize/HTMLEmitter.java:377-379`). `&nbsp;` is only a legal XML name when a DTD
declares it; the DTD-less `application/xhtml+xml` this unit serves has none, so a real client-side
XML parser rejects it ("Entity 'nbsp' not defined") whenever U+00A0 reaches the serializer.
`show.xsl.tpl` itself already emits U+00A0 correctly, as the legal numeric reference `&#160;` —
XSLT compilation resolves that to the real character before Saxon re-serializes it, so the bug is
entirely in the serializer, not the stylesheet.

Fixed in Java only, via the same `SerializerFactory.newHTMLEmitter(Properties)` extension point
used (and reverted) above: new class `SerializerFactoryHtmlNbspFix.java` subclasses
`net.sf.saxon.lib.SerializerFactory`, returning a small subclass of whichever stock HTML4/HTML5
emitter Saxon would have picked, overriding `characters(...)` to intercept only U+00A0 and emit it
via the same numeric-character-reference mechanism (`&#xA0;`) Saxon's own `writeEscape` already
uses for other out-of-target-charset characters — every other character, and any content already
serialized with escaping disabled (e.g. real `<script>`/`<style>` CDATA passthrough), passes
straight through to Saxon's own stock `characters(...)` unchanged. `writeEscape` itself couldn't
be overridden directly: it is a single ~120-line method reading fields not visible outside
`net.sf.saxon.serialize`. `SupplierVfsFolderXslTemplatesCachedSaxon`'s static init now registers
this factory.

**CORRECTION (2026-09-01) — the CDATA-wrap mechanism below (`DisableEscapingNeutralizingReceiver`,
`SerializerXhtmlDisableEscapingNeutralizing`, and the client-side unwrap script) is removed.**
Pages are now served as `text/html` (fixed a separate menu bug), and under HTML5 parsing
`<![CDATA[...]]>` has no special meaning — it becomes a "bogus comment" that swallows content
unpredictably, breaking the DataTables script loading this mechanism existed to protect
(confirmed live: `ReferenceError: jQuery`, a stray literal `]]>` in the rendered page). Human-owner
decision: "NO CDATA NEEDED, HTML5" — HTML5 natively supports raw embedded `<script>`/`<style>`
blocks in server-rendered markup, unlike strict XML (the reason CDATA-wrapping existed at all), so
`disable-output-escaping="yes"` content (the DataTables `rawHeadData` blob) can now just pass
straight through raw/unescaped. `XslServerRender.transform` uses a stock s9api `Serializer`
directly — no custom `Receiver`, no CDATA-wrapping, no client-side reconstruction step; Saxon's own
`XMLEmitter` already emits `DISABLE_ESCAPING` content literally, which is exactly the desired
behavior once the output is HTML5, not XML. `input-label-block-visibility.js`'s
`initRawHeadDataUnwrap`/`rawHeadDataExtractBlocks`/`rawHeadDataParseAttrs`/`rawHeadDataActivateBlock`
removed accordingly — the raw blocks are already live in the initial HTML5-parsed DOM. The whole
history below (why the CDATA design existed, its single-block-regex predecessor, its four-block
bugfix) is kept for archaeology only; none of that code exists in the tree anymore.

**`XslServerRender.transform` prepends a minimal HTML5 doctype, and reports+throws on failure
instead of returning null.** `show.xsl.tpl`'s own `xsl:output` declares no doctype-system, so this
server-rendered output has none either — unlike every other reply this framework has served, which
resolved to a real `html`/`htm` `HtmlDomTargetContext` reply carrying its own doctype further up
the chain. A doctype-less document, if content negotiation ever lands it on the `text/html` parser
instead of the XML one, renders in quirks mode — a mode real production traffic has never actually
been in — so `transform` prepends `<!DOCTYPE html>` (valid, subset-free, legal preceding an XHTML
document same as an HTML one) to keep every reply through this path in standards mode
unconditionally. Failure handling was a bare `return null`: every failure (missing/uncompiled
stylesheet, malformed xml, transform error) silently fell back to `WebContextXml`'s plain text/xml
reply with zero trace of why, which made the "`?___output=xhtml` silently returns xml" symptom
impossible to root-cause. `transform` now reports it (same `Report.exception`/`Report.debug` idiom
used elsewhere, e.g. `SkinImpl`'s `SKIN-LOADER`) and throws `RenderException` instead of swallowing
it.

**`renderMessage`/`renderReplyIfNeeded` render a styled AE3 error/message page through `show.xsl`
instead of forwarding a reply unrendered.** `renderMessage` builds a
`<message layout="message" code="..." title="...">` XML document in the same shape
`MakeMessageReplyFn.js`'s `makeMessageReply(context, layout)` builds for a
`{layout:"message", reason, message, detail, code}` object (root element name, the
`layout`/`code`/`title` attributes, the unconditional `<reason>` child defaulting to "Unclassified
message.", the `<message debug="x-string" class="code style--block">`/`<detail ...>` children for
plain-string content), then renders it through "show.xsl" — the one local stylesheet whose root
template dispatches on `@layout` and has a `*[@layout='message']` template. `renderReplyIfNeeded`
returns a `ReplyAnswer` unchanged when it is already final, binary, a file, or a redirect (3xx) —
the exact same gates `ru.myx.ae3.skinner.SkinnerAbstract#handleReply`/`#handleReplyOnce` use to
decide a reply needs no further rendering, copied here verbatim since this is the same decision
applied to the skin-standard-xml family instead of skin-standard-html — otherwise it builds a new
`application/xhtml+xml` reply carrying the same code, attributes, and flags as the original, with a
body extracted the same way `SkinnerAbstract.handleReplyOnce` extracts title/body from a
textual/empty/exotic-object reply, rendered via `renderMessage`.

**`WebContextXmlXhtml`'s render-failure handling has two fallback tiers, both deliberate.** An
explicit `___output=xhtml` request was deliberately asked for, so a `RenderException` from
`XslServerRender.transform` surfaces loudly instead of silently degrading to the client-side-XSLT/
text/xml reply (that silent fallback is `WebContextXmlAutoDetect`'s job, for the implicit/default
path only) — rendered through the same real message-layout → show.xsl path
`Share.js`/`UiBasic.js`'s `makeServerFailureLayout` → `MakeMessageReplyFn.js`'s `makeMessageReply`
→ `show.xsl.tpl`'s `*[@layout='message']` template already uses for a genuine styled AE3 error
page, built synchronously via `renderMessage`, no exception thrown. If `show.xsl` itself is
unreachable/broken (the inner `renderMessage` call throws too), a last-resort hand-rolled HTML
error page is returned instead, kept independent of the rendering pipeline that just failed twice
so a reply is never left unanswered.

**Script/style raw blocks reaching `XslServerRender`'s `DisableEscapingNeutralizingReceiver` are
always CDATA-wrapped whole, unconditionally — no tag-detection/regex layer — and a client-side
script reconstructs the real elements from the CDATA text on page load (2026-08-31 fix, replacing
the single-block-regex design below).** The general fix plain-escapes any `disable-output-escaping`
content reaching this Java rendering path; that alone makes `rawHeadData`'s real production
DataTables init blob (built by `Ae3WebService.js`/`AcmWebService.js`'s `prepareHtmlTable()`, reached
via `DataTable.jso`'s `context.rawHtmlHeadData`) well-formed but permanently inert text, not a fix —
it's meant to become real, live, executing `<script>`/`<style>` elements.

An earlier version of this fix (kept here for history, since the same coupling-risk analysis still
applies below) special-cased a `characters()` event whose entire raw value was a single
self-contained `<script>...</script>`/`<style>...</style>` block, matched via an anchored regex
(`RAW_TAG_WRAPPER`), and CDATA-wrapped only the interior, keeping the outer tag text raw so the
element itself stayed live. **Found broken post-deployment (2026-08-31): the real `rawHeadData`
payload is never a single block** — `prepareHtmlTable()` concatenates **four** raw elements into one
`characters()` event (two library-loading `<script src="...">` tags for jQuery and
`jquery.dataTables.min.js`, one inline init `<script>`, one `<style>` block), which the anchored
single-block regex never matched, so the whole blob silently fell through to the plain-escaping
default — inert text, live-confirmed via `X-Debug-Origin: WebContextXmlAutoDetect` header evidence
on `ae3.myx.nz/monitoring/runtimeStatsLog`, a page that genuinely reaches `XslServerRender.transform`
(unlike `preview.ndss.knt9.xyz`'s equivalent NDSS page, whose `X-Debug-Origin: LAYOUT_FINAL` reply is
already final and short-circuits before this class is ever reached — that page's working DataTables
rendering goes through the plain client-side-XSLT/`text/xml` path instead, a real browser's own
XSLT engine having no single-block restriction). A human-owner design decision (two options
presented, `show.xsl.tpl` explicitly kept off-limits for edits — "No, keep it off-limits") settled
the real fix as: drop the regex/tag-detection layer entirely, always CDATA-wrap the whole raw value
(single block, four blocks, anything), and move the "make it live again" responsibility to the
client, since a CDATA section's content is delivered to the DOM as inert text regardless of what a
server-side serializer does — no server-side mechanism can make markup inside a CDATA section
execute, only a client-side script reading it back out can.

Saxon's own stock `cdata-section-elements` mechanism (`net.sf.saxon.serialize.CDATAFilter`,
confirmed by reading its source) still can't reach this content, for the same reason as before: it
keys off real `startElement`/`endElement` events on its own element stack and explicitly bypasses
itself whenever `DISABLE_ESCAPING` is set on a `characters()` event ("if the user requests
disable-output-escaping, this overrides the CDATA request") — this raw blob never generates real
element events for it to key off, arriving as one opaque, already-serialized string regardless of
how many blocks it represents. `DisableEscapingNeutralizingReceiver.characters()` now simply calls
`emitAsCdata` on the entire raw value whenever `DISABLE_ESCAPING` is set, full stop — the
open-tag-raw/interior-CDATA split, the anchored regex, and the plain-escaping fallback for anything
that didn't match are all gone; `emitAsCdata`'s own `"]]>"`-splitting logic (required by the CDATA
XML-spec regardless of design, unchanged) is the only "loop" left.

Coupling risk (flagged in review, still applies — arguably more central now, since the mechanism
fires unconditionally instead of on one narrow matched shape): this mechanism is correct only as
long as three pieces of undocumented Saxon-internal behavior hold — `ReceiverOptions.DISABLE_ESCAPING`'s
exact semantics, `CDATAFilter`'s own bypass-on-disable-escaping behavior, and
`CharacterMapExpander`'s pass-through of already-disabled-escaping events — none of which are part
of Saxon's public API contract. A Saxon version upgrade could change any of them with no
compile-time signal; re-verify this class against the real captured-XML equivalence harness (see the
Saxon-HE engine-swap entries above) after any Saxon jar bump.

**Client-side unwrap: `skin-standard-xml/$files/input-label-block-visibility.js`.** Since
`show.xsl.tpl` is off-limits and there's no wrapper element around the `rawHeadData` value-of (it's
a bare disable-output-escaping text/CDATA child of `<head>`, sibling to `<head>`'s other,
all-element children), the unwrap script can't be targeted in by id/class or added as a new
`<script src>` in the template. Two things make this work without either: (1) a direct
`CDATA_SECTION_NODE` (`nodeType === 4`) child of `<head>` is an unambiguous marker — nothing else
this template emits into `<head>` is ever a CDATA section, so no id/class is needed; (2) this file
is one of the few `skin-standard-xml` assets already guaranteed loaded on every page the skin
renders (via `show.xsl.tpl`'s own `initAll()`/`require.script()` bootstrap), so the new code can
live in an existing file instead of a new one. `initRawHeadDataUnwrap()` walks `document.head`'s
children for CDATA sections, concatenates their `.data` in document order (handles the rare
multi-section case `emitAsCdata`'s own `"]]>"`-splitting produces), and hands the result to
`rawHeadDataExtractBlocks` — a hand-rolled scanner, deliberately not `DOMParser`/`innerHTML`-based:
this document may be XML (`application/xhtml+xml`), where `innerHTML`'s fragment-parsing algorithm
enforces XML well-formedness and would choke on a bare `<` inside the inline script's own text (the
real `sDom` value contains exactly that: `'<"tbar-up"fripl<"ui-clear">>t'`). Scanning for the
literal closing-tag token only, ignoring any other `<` in between, matches HTML's own raw-text
parsing rule for `<script>`/`<style>` and sidesteps the well-formedness trap entirely.
`rawHeadDataActivateBlock` then builds each real element via `document.createElement` +
explicit `setAttribute`/`textContent` (never `innerHTML`, which never executes a `<script>` it
inserts), setting `async = false` on a `<script src>` so dynamically-inserted library scripts keep
their document-order execution (jQuery before `jquery.dataTables.min.js`) instead of racing.

**Verified 2026-08-31, real evidence, not just source-reading:**
- `RenderDoeRawHeadShare.js` (`unit-test/magic-tester/testpages/`) was corrected to a byte-faithful
  reproduction of `prepareHtmlTable()`'s real four-block output (previously only ever wrapped one
  bare `<script>`, which is why the old gap wasn't caught — see git history/this entry's prior
  revision for that shape).
- Compiled the fix (`javac` into this project's own `bin/`, picked up ahead of the axiom's packaged
  jar per `verify-ae3-web-dispatch.test.sh`'s own classpath assembly) and ran it against a real, isolated,
  loopback-only local AE3 server (`unit-test/magic-tester/verify-ae3-web-dispatch.test.sh start`), then
  fetched `Host: ae3-test-doe-rawhead.local` with `Accept: application/xhtml+xml` — a real `200`,
  `Content-Type: application/xhtml+xml`, `show.xsl.tpl` used completely unmodified.
- `xmllint --noout` on the real response body: well-formed. Python's `xml.dom.minidom` (a real XML
  DOM parser, same CDATA-node semantics any browser's XML parser is spec-required to produce) on the
  same body: exactly one `CDATA_SECTION_NODE` child of `<head>`, its concatenated `.data`
  byte-identical to the original four-block source payload — the whole blob round-trips through
  Saxon's server-side serializer with zero corruption.
- Regression-checked `render-ok`/`render-showfail` hosts (`probe-testpages`, all five Accept-header
  cases): unchanged `200`s, still well-formed `application/xhtml+xml` bodies — this fix's
  unconditional CDATA-wrapping didn't visibly disturb any other `disable-output-escaping` content
  path.
- Ran the real, unmodified `rawHeadDataExtractBlocks`/`rawHeadDataParseAttrs`/
  `rawHeadDataActivateBlock`/`initRawHeadDataUnwrap` functions (loaded verbatim from
  `input-label-block-visibility.js`) through a real JavaScript engine (`jsc`, JavaScriptCore) against
  that exact real extracted CDATA string, with a minimal DOM shim for `document.head`/
  `createElement`/`appendChild`: all four blocks correctly identified in order (script, script,
  script, style), correct `src` attributes, the tricky raw `<"tbar-up"` `sDom` text preserved
  unmangled in the reconstructed inline script's `textContent`, both `<script src>` elements built
  with `async = false`. No real browser was available in the sandbox this fix was built in (no
  `node`/`puppeteer`/Chrome) — this is the strongest evidence achievable there; a real-browser
  spot-check (libraries actually loading, `dataTable()` actually initializing, the `<style>` actually
  applying visually) is still worth doing before/at release.

**`WebContextXml.getResultReply()` now recognizes the `{layout:"final", type:<content-type>}` reply-object sentinel generically, not only a hardcoded `"text/xml"` match.** This sentinel is a generic, pre-existing, cross-cutting AE3 convention — "already fully rendered, serve `content` raw with `type` as the HTTP Content-Type" — produced symmetrically by multiple standard-skin `LayoutDefinition`s (`ae3.sdk`'s `resources/skin/skin-standard/layouts/Xml.jslt` and sibling `Html.jslt`, at minimum), not something specific to XML output; see `FormatSAPI.java`'s javadoc (~line 1570) for the contract. `getResultReply()` now branches on any non-empty `type`. The `X-Debug-Origin: LAYOUT_FINAL` cases referenced earlier in this file (the welcome page, `preview.ndss.knt9.xyz`) are instances of this same generic sentinel, not an XML-only mechanism. General pattern, cross-referenced from `keeper-ae3.armed.md`'s own Domain knowledge.

**CORRECTION — a later edit in this session family had narrowed the final-layout branch to only `text/xml`; reverted to the committed `b987e48` behavior.** `WebContextXml.getResultReply()`'s `"final".equals(layout)` branch reads `type` with `trim()`, and whenever `type.length() > 0` it replies with `content`, `code`, and `Content-Type` set to `type` verbatim, then `setFinal()` — the reply is sent straight through unchanged, its content type never rewritten to `text/xml` or anything else. A `final` reply of type `text/html` therefore passes through as `text/html`, and one of type `text/xml` passes through as `text/xml`.

**New registration: `xslt-xhtml-detect.json` (`extensions: ["xslt-xhtml-detect"]`) now also carries `contentTypes: ["application/xhtml+xml"]`, `priority: 1.0`, referencing `WebContextXmlAutoDetect`.** The content type is additive next to the existing `extensions` entry, not placed on `xhtml.json` — that file keeps registering `WebContextXmlXhtml` by extension only (`priority: 0`), no `contentTypes` entry.

**Live-verified (`unit-test/magic-tester/verify-ae3-web-dispatch.test.sh`): with `___output-client-detect` absent, `WebContextXmlAutoDetect` now answers an `application/xhtml+xml` Accept ahead of `text/html`, deterministically by the new priority.** Against `ae3.local`: `Accept: application/xhtml+xml` alone, and `Accept: text/html,application/xhtml+xml,*/*`, both resolve to `WebContextXmlAutoDetect`; no `Accept` falls through to the same class via the tier-4 wildcard. `WebContextOutputRegistry.findBest`'s strict-less-than / first-token-on-tie comparison is unchanged — this is the new `priority: 1.0` winning the comparison, not a ranking-logic change. Two new `{layout:"final", ...}` test pages (`render-final-xml.local`, `render-final-html.local`) each come back with their own `Content-Type` — `text/xml`, `text/html` — unchanged, confirming the `b987e48` restore end-to-end.

**Staleness, measured 2026-11-04: only the tier-4 phrase in the paragraph above is out of date; its
result stands.** `c86495a` removed the wildcard descriptor in the very commit that carries this
paragraph, so no tier-4 wildcard exists for an Accept to fall through to now. The recorded outcome —
both Accept headers resolve `WebContextXmlAutoDetect`, `findBest`'s comparison unchanged, the two
`{layout:"final"}` pages keeping their own `Content-Type` — is unaffected: it rests on the
`priority: 1.0` content-type registration, which is the tier-3 route.

**PLANNED FIX, approved but not yet implemented (2026-09-01) — revert `show.xsl.tpl` line 9's `<xsl:output>`, paired with explicit Saxon `Serializer` configuration in `XslServerRender.java`. Scoped to this checkout (`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/`) only — a separate `/Volumes/ws-2017/` checkout of this same repo is not the target.** Commit `8687e307` ("* XHTML mode") changed line 9 from `<xsl:output method="html" indent="no"/>` to `<xsl:output method="xhtml" indent="no" omit-xml-declaration="yes"/>` to fix the Saxon path's void-element self-closing behavior — but this declaration is also read directly by the old client-side-PI path (`WebContextXml`'s raw reply, browser-side XSLT), which never goes through Saxon. Flipping it to `xhtml` silently switched that client-side path's result parsing from lenient HTML to strict XML, turning a previously-harmless raw `<"` in DataTables' `rawHeadData`/`sDom` config into a real XML parse error in production (`https://ae3.myx.nz/monitoring/runtimeStatsLog?...&___output=xml`, confirmed live: "StartTag: invalid element name"). Approved fix, both parts required together:
1. Revert line 9 to `<xsl:output method="html" indent="no"/>`, its pre-`8687e307` state — fixes the client-side path.
2. Set `Property.METHOD = "xhtml"` and `Property.OMIT_XML_DECLARATION = "yes"` explicitly on `XslServerRender`'s Saxon `Serializer` in Java, so the server-side path stops depending on the stylesheet's own `<xsl:output>` — the revert then can't re-break it, since Java-side serializer properties take precedence over the stylesheet's own `xsl:output`.

**Flagged conflict, not resolved here**: this file's own entries above, and `CLAUDE.md`'s `## Gotchas` section, document `show.xsl.tpl` as owned by `keeper-acm` and permanently off-limits to edit — including a recorded human-owner decision to keep it off-limits. The approved fix above edits this same file's line 9. Recorded as-is, per the approving instruction; not resolved in either direction here.

**Both parts of that fix are landed** (`show.xsl.tpl:9` is `<xsl:output method="html" indent="no"/>`; `XslServerRender` sets the two serializer properties in Java).

**The Saxon `Serializer`'s `METHOD` property must be `"html"`, never `"xhtml"`, while these replies are served `text/html`.** Every server-rendered path here sets `Content-Type: text/html` (`WebContextXmlXhtml`, `WebContextXmlAutoDetect`, `XslServerRender.renderReplyIfNeeded`). Saxon's `method="xhtml"` escapes `<script>`/`<style>` text as XML; `method="html"` emits it raw, per HTML's own CDATA content model for those two elements. `show.xsl.tpl` carries real JavaScript with raw `&&` operators inside `<script><![CDATA[...]]>` blocks (`window.Effects && Effects.Busy && ...`, `ob.waiting && !ob.progress && ...`) and a `'&amp;'` source token at line 176 that parses to a bare `&` — under `xhtml` these serialize as `&amp;&amp;`/`&amp;`, and a browser parsing the reply as HTML never resolves entity references inside `<script>`, so the JS engine receives the literal entity text and the whole block dies with a syntax error. The page still returns 200 with complete markup, which is what makes this fail quietly. The `"xhtml"` value came from the 2026-09-01 approved fix above, written while this path still replied `application/xhtml+xml`; its own motivation (void-element self-closing) buys nothing under HTML5 parsing, where a trailing slash on a void element is ignored either way.

The `nbsp-fix` character map stays load-bearing under `method="html"`: Saxon's `HTMLEmitter` hardcodes U+00A0 to the literal `&nbsp;`, and the map intercepts it to `&#160;` before the emitter sees it. `OMIT_XML_DECLARATION` is inert under `method="html"` — `HTMLEmitter` writes no XML declaration regardless — and is kept only so the property set stays explicit rather than depending on the stylesheet's own `xsl:output`.

## `test/ru/myx/ae3/l2/xml/TestXslTplCompile.java` — compiling the skin templates without a server

Compiles every `*.xsl.tpl` under the roots it is given through the same two steps the server's own
skin-template cache runs — `stripTplWrapper`, then
`new net.sf.saxon.TransformerFactoryImpl().newTemplates(...)` — and exits non-zero when any of them
fails. The server runs that compile lazily, on the first request needing the skin
(`SupplierMapAbstractCached.get` -> `SupplierVfsFolderMapCached.checkReload` ->
`SupplierVfsFolderXslTemplatesCachedSaxon.runDescriptorMapper`), so a stylesheet compile error is
otherwise reachable only as a live HTTP 500.

Run from this repo's own root, no build step (JDK single-file source launch):

```
java -cp ../ae3.pkg.lib.util.saxon-he/jars/Saxon-HE-9.8.0-15.jar \
     test/ru/myx/ae3/l2/xml/TestXslTplCompile.java
```

Roots may be named explicitly to check a built axiom's own packaged skin copy instead of these
sources. Exit status: `0` all compiled, `1` at least one did not, `2` the check's own controls failed
and its result means nothing. `--self-test` runs the controls alone.

Three controls run before any result is reported, so a clean report is never a check that merely
could not fail: a deliberately broken stylesheet must be rejected **and** must yield a captured
diagnostic; a sound one must be accepted; and the `stripTplWrapper` copy is compared against
`../ae3.sys.pkg.base/java/ru/myx/ae3/util/fn/SupplierVfsFolderXslTemplatesCached.java`, the only
git-tracked copy of that method. The drift guard fails closed — an unreachable or renamed original is
a failure, never a skip.

Saxon's own thrown `TransformerConfigurationException` carries no error text, no line and no file —
the diagnostics exist only in whatever `ErrorListener` is installed, and static stylesheet errors
arrive through `fatalError`, never `error`. A listener is installed for that reason. Warnings
(`SXWN9000`) still return a non-null `Templates` and are counted, not failed on. The file is read
with `new String(Files.readAllBytes(...), UTF_8)`, matching AE3's own VFS decode, which is lenient;
`Files.readString` is strict and would turn a servable file into an `IOException` instead of a
verdict. A UTF-8 BOM is deliberately not stripped — it survives `trim()` on the server too.

Nothing compiles this file: the distro `source-process:compile-java` stage compiles only a project's
own `java/` directory, and this repo's `.classpath` carries no `test` source entry. Adding one would
make Eclipse compile this class against a project classpath holding no Saxon jar. `test/` as the
source root also keeps the production siblings off the launcher's source path.

**`show.xsl.tpl` does not compile in this tree today** — two `XPST0008` static errors, line 1265
`parentInputValue` and line 2136 `itemZoom`, on the committed `cf0cf39` copy, byte-identical in every
checkout and in every built-axiom copy. Stripped-text line numbers equal file line numbers here,
since the ACM.TPL bookend is a single prefix on line 1. Not fixed: that file is off-limits.

**CORRECTION (2026-09-01, later same day) — the claim directly above is now stale; re-running the
check just now against this same checkout's live sources (no root args, i.e. exactly the "these
sources" case the claim above describes) reports a clean compile:**
```
OK    ./ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/layout.xsl.tpl
OK    ./ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl (8 warnings)
OK    ./ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/showAuth.xsl.tpl
OK    ./ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/showState.xsl.tpl
---- 4 checked, 0 failed, engine net.sf.saxon.TransformerFactoryImpl
```
`show.xsl.tpl` on disk now (`resources/skin/skin-standard-xml/show.xsl.tpl`) carries an `Sep 1 14:58`
mtime, after whatever earlier state the two-`XPST0008` claim described — something changed the file's
compile outcome since that entry was written (root cause not chased down here: could be the file
itself, could be an engine/classpath change upstream — not determined this pass). **Live-path
corroboration, not just the standalone check**: a fresh, isolated `verify-ae3-web-dispatch.test.sh`
instance (clean boot, no server-side cache reuse possible) probing
`unit-test/magic-tester/testpages`' own `render-showfail` page (`RenderShowFailShare.js`, `xsl:
show.xsl`, content `<view title="...">, no `layout` attribute`) both via its direct
`ae3-test-render-showfail.local` host and via `UniversalTestShare`'s `/render-showfail` path returns
a real `200` (not `500`) for `Accept: application/xhtml+xml` and for explicit `?___output=xhtml`
alike, byte-identical either way (`Content-Length: 2982`) — consistent with `show.xsl.tpl` compiling
successfully and `WebContextXmlXhtml.getResultReply()`'s `RenderException` catch/500 path
(confirmed present and correct by `javap` disassembly of the live `bin/` class, matching source)
never firing. The response body is the source `<view>` element echoed essentially unprocessed inside
the skin's generic page chrome — expected given the content has no `@layout` attribute for
`show.xsl.tpl`'s `@layout`-dispatching root template to match, not a rendering bug.

**Practical consequence: `render-showfail`/`ae3-test-render-showfail.local` no longer demonstrates a
render *failure* the way its name and both this file's and `unit-test/magic-tester/README.md`'s own
prior write-ups describe** ("the one template confirmed to fail XSLTC compile", "reproduces that
known failure through the real dispatch/render path"). That premise depended on `show.xsl.tpl` being
broken, which this pass finds it currently is not. Not corrected further here (renaming/repurposing
the test page, or re-verifying whether the two `XPST0008` errors above are truly gone vs. masked, is
a judgment call left for the human owner / `keeper-acm` given `show.xsl.tpl`'s off-limits status) —
flagged so the stale claim above doesn't keep being read as current.

`unit-test/magic-tester/verify-ae3-web-dispatch.test.sh` remains the deeper end-to-end probe, and is not a
substitute for this check: its `cmd_probe` counts only an unreachable endpoint as a failure, so a real
`500` prints in its table and the script still exits `0`.

**Saxon's HTML40Emitter gates *every* HTML-awareness decision on `hasURI("")`, not just script/style —
so patching one of them at the emitter is symptom-by-symptom, and the served page currently carries a
second, unfixed instance of the same root cause.** `HTMLEmitter.startElement` (Saxon-HE 9.8.0-15
sources, `net/sf/saxon/serialize/HTMLEmitter.java:243`) decides raw-text `<script>`/`<style>` handling
with `elemName.hasURI("")`; `HTML40Emitter.isHTMLElement` (`HTML40Emitter.java:53`) decides
void-element handling with `name.getURI().equals("")`. Same gate, two places. `show.xsl.tpl` declares
no `html-version`, so `HTML40Emitter` is the emitter actually in use — and because its result tree is
XHTML-namespaced, **both** decisions come out wrong. Measured on the real server-rendered
`complicated-fields` page: 39 entity references inside `<script>` bodies across 4 of 8 blocks, and 15
spurious end tags for void elements — `</meta>` x3, `</br>` x1, `</img>` x8, `</link>` x2,
`</input>` x1. `</br>` is worse than inert: an HTML parser reads it as a second `<br>`.

`HTML50Emitter.isHTMLElement` (`HTML50Emitter.java:59`) already accepts `NamespaceConstant.XHTML`
alongside the empty URI, so Saxon made the namespace-aware choice for the void-element check and not
for the script/style one — the `hasURI("")` at `:243` reads as an oversight rather than a design.
Setting the `html-version` output property to "5" therefore fixes the 15 void tags in one line with no
new class, and does **not** fix script/style, because that check lives in the shared base class and is
`hasURI("")`-only in both emitters. Useful mainly for telling the two defects apart.

The served page already carries `xmlns=""` on 5 subtrees: those parts are handled correctly by stock
Saxon while their XHTML-namespaced siblings are not, in the same document. Normalising the namespace
away before serialization therefore closes both defects at the cause with one mechanism, where an
emitter subclass closes one and leaves the other. Constraint if that route is taken: strip only
`http://www.w3.org/1999/xhtml` and leave any other namespace intact — this page emits no `<svg>`/
`<math>`, but that is measured for this page, not proven for every page on this path, and a blanket
strip would damage foreign vocabulary the day one appears.

**Measuring this defect: count entity references inside `<script>` element bodies, never in the whole
document.** An entity in an attribute value (`href="/x?a=1&amp;b=2"`) is correct and must not be
counted — that is the false-positive side, and a whole-document grep fails it. The complementary
control is a script body carrying `&amp;`/`&nbsp;`/`&#160;`/`&#xA0;`, which must come back non-zero.
A second instrument that does not share the first one's parser: feed each `<script>` body to a real
JavaScript engine (`osascript -l JavaScript`, `new Function(src)` parses without executing). On the
unfixed page 3 of 8 blocks are `SyntaxError` — the three nested-frame blocks whose
`window.Effects &amp;&amp; ...` is not valid JavaScript, which is exactly why those frames never
appeared on the server-rendered path. The two instruments have different sensitivities and both are
worth running: the confirm block's `? '?' : '&amp;'` is a valid JS string literal, so it parses clean
while still building a wrong URL — the entity count catches all 4 blocks, the parse check catches 3.

**`?___output=html` and `?___output=txt` return 501/500 `Layout 'formatted' is not known` on
`complicated-fields`/`data-form`.** Pre-existing and unrelated to the serializer work — reproduced
identically on an instance whose classes predate any change here. `ReduceDataViewGrid*Fn.js` put an
object-valued `field.title` straight into their `elements` list. Open, not routed to an owner yet.

**Resolved: the XHTML namespace is normalized away before the emitter, in
`XslServerRender.XhtmlNamespaceStrippingReceiver`.** Human-owner decision, taken against the three
routes above. One mechanism closes both defects through stock Saxon: `hasURI("")` then matches, so
`<script>`/`<style>` content serializes raw and void elements get no end tag, with no emitter subclass
and no dependence on `HTML40Emitter`/`HTML50Emitter` internals. `METHOD=html` stays — it is the
correct contract for the `text/html` these replies carry and selects the emitter family this works
through.

Only `http://www.w3.org/1999/xhtml` is stripped; `namespace()` events for any other URI forward
unchanged, so `xmlns:layout` still appears on the root and a foreign vocabulary (SVG, MathML) reaching
this path keeps the namespace its own serialization rules need. Attribute names are untouched: an
unprefixed attribute is already in no namespace, and neither emitter decision reads attributes.

**The interposition is a `Serializer` subclass, not a `Destination` wrapper, and that is load-bearing.**
`XsltTransformer.setDestination` special-cases an actual `instanceof Serializer`; that branch is what
applies `show.xsl.tpl`'s own `xsl:output` declaration and merges in the U+00A0 character map. A
hand-written `Destination` wrapping a `Serializer` silently loses both. Both `getReceiver` overloads
are overridden because that same branch calls the `PipelineConfiguration` one. Same shape the
since-removed `SerializerXhtmlDisableEscapingNeutralizing` used, kept for that reason.

The receiver sits at the head of the chain, ahead of `CharacterMapExpander`, and does not disturb it:
the `render-nbsp` page still serializes U+00A0 as `&#160;` with no named `&nbsp;` and no unmapped raw
U+00A0.

Measured on the real server-rendered pages, with both instrument controls run alongside: entity
references inside `<script>` bodies 39 -> 0 on `complicated-fields`; spurious void end tags 15 -> 0 on
that page and 0 across all 50 HTML-bearing bodies of the full testpage battery (the same sweep counts
15 on the pre-change page, so it can detect them). Every `<script>` body parses in a real JavaScript
engine, 8 of 8, against 5 of 8 before. `?___output=xml` is byte-identical to its pre-change reply apart
from the request timestamp, PI intact. Battery: 135 cases across 15 hosts, no new failures.

In-document control for the strip being scoped rather than blanket: five elements on this page
(`alias`, `internal`, `license`, `manual`, `rawQuery`) previously carried `xmlns=""` undeclarations
because they sat in no namespace inside XHTML-namespaced parents. After normalization the parents are
no-namespace too, the undeclarations are gone as unnecessary, and all five elements still serialize.

## The three live `ae3/txt` call sites ask for a member it does not export

Three live helper call sites ask `ae3/txt` for a member it does not export, and the same member is missing from every sibling module. Measured 2026-11-09 by reading source, and re-measured 2026-11-24.

`/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/txt.js`, 33 lines and 958 bytes, exports exactly four members: `makeDataTableText`, `makeDataTableBinary`, `makeDataTableMessage` and `makeDataTableReply`, each delegating to `csv.js`. It exports no `makeDataViewReply`.

The three `txt` arms that reach for it, all in `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml/helper/`:

- `MakeSelectViewReplyFn.js:31` calls `require("ae3/txt").makeDataViewReply` behind the `if(query?.parameters.___output){` guard at `:26`.
- `MakeSequenceReplyFn.js:30` does the same behind `:25`.
- `MakeDataFormReplyFn.js:33` does the same behind `:28`.

Each of those three switches carries an `xls` arm above the `txt` one and a `pdf` arm below it, so a `txt` line sits two above its `pdf` line. The earlier figures for this paragraph, 33, 32 and 35, were the `pdf` arms of those same three switches.

The control sits beside them. `MakeDataTableReplyFn.js:50` requires `makeDataTableReply` on the `txt` arm, which `txt.js` does export. The earlier figure, `:52`, was that switch's `pdf` arm.

A fourth `makeDataViewReply` line is unreachable rather than broken. `MakeDocumentationReplyFn.js:24` sits one line below the `throw "No XLS support for 'documentation' layout.";` at `:23`, inside the same `if(query?.parameters.___output === "xls"){` block, so nothing reaches it.

One further site is dead rather than broken. `MakeMessageReplyFn.js:54` requires `makeMessageReply`, and its whole block is behind the literal `if(false && query?.parameters.___output){` at `:47`.

The gap is wider than `txt.js`. `makeDataViewReply` occurs 0 times in `xls.js`, `pdf.js`, `html.js`, `csv.js` and `txt.js`, while 10 lines across `MakeDataFormReplyFn.js`, `MakeSelectViewReplyFn.js`, `MakeSequenceReplyFn.js` and `MakeDocumentationReplyFn.js` call it on those three targets. So a repair aimed at `txt.js` alone would leave the xls and pdf legs of the same switch equally broken.

The seven copies of both scripts in the place are md5-identical: `txt.js` `5f286fdf9e686c2246d9688d3bdb040e` at 958 bytes, and `csv.js` `ca97da603c4cdfe93d71943db00b8359` at 3,961 bytes, the latter present in all seven of those folders. So no checkout holds a corrected version to pull.

This is a reading, not a run. Each call sits behind a `___output` request parameter and no such request was made, so which of these branches a live server reaches is unmeasured. Whether the repair belongs here or in the five modules is a design question, and it is with `magic-coordinator`.

Provenance: the three `txt` arm line numbers, the control's line and the unreachable fourth arm were corrected on 2026-11-24 between 17:44 and 17:50 +0200. The probe ran over both copies of the folder, the axiom's and this project's, and `diff -rq` reports the two identical.

## Symlinks in this project (measured 2026-11-10)

One link in this project arrived on 2026-11-06 in the same eight-second window as 49 self-links in `acm-cvs/sys-current`.

`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/lib/ae3.l2.xml/ae3.l2.xml` is a symbolic link, mtime `2026-11-06 07:52:59`, pointing at `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml` (a real folder, 4 entries). `git status` in this project reports it untracked.

It is the only link here. `find /Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml -type l` lists 1, and the 83 `ae3*` projects of this place hold 1 link between them.

The shape differs from the axiom's. The axiom's 49 point at their own parent directory. This one points at another tree. Both arrived inside `07:52:54`-`07:53:01`, so one tool wrote both, and a reader looking for that tool's trace reads this line with the axiom's.

Read-only survey, 2026-11-10: 3438 directories probed to depth four or five across `/Volumes/workspace`, `/Volumes/ws-2017` and `/Users/myx` give exactly two axiom trees (`boot.jar` + `axiom/` + `settings/`), `acm-cvs/sys-current` and `acm-cvs/sys-release`. Only `sys-current` carries the self-link shape.

## ae3/txt and ae3/csv read a bare name that no function declares (measured 2026-11-10)

The same two scripts carry a second fault, and it is not the export gap above.

- `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/txt.js:15` reads `name` inside `makeDataTableMessage`, and `:24` reads it inside `makeDataTableReply`. All 33 lines hold 0 `const`, `let` or `var` declarations of `name`.
- `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/csv.js:73` declares it once, inside the `$output(csv){` block opened at `:72` and closed at `:149`, in `makeDataTableText`. Its reads at `:160`, `:161` and `:170` sit in the two functions below that one, so the declaration does not reach them.
- The two sibling targets doing the same job declare it in each function that reads it. `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/pdf.js:78` and `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/html.js:169` each open `makeDataTableReply` with `const name = layout.name || 'data';`.
- `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/xls.js` declares it six times, at `:66`, `:247`, `:414`, `:422`, `:430` and `:436`, once in every function that reads it. Control: its reads at `:69`, `:250`, `:416`, `:417`, `:424`, `:425`, `:431` and `:437` each fall inside one of those functions.

A bounded probe over the 18 modules in `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3/` gives `txt.js` and `csv.js` as the only two with a read the file's own declaration does not cover. `txt.js` is the narrower case: it declares `name` nowhere at all.

A JavaScriptCore control answers the language rule, not AE3's engine. A function reading an undeclared `name` gives `ReferenceError: Can't find variable: name`. The same function with `const name = "data"` returns `data.txt`. A sibling function still fails after another function declares the variable locally. AE3's ECMA dialect is a different engine, so whether its global scope supplies a `name` is unmeasured here, and `ae3.js` defines no such global.

Reaching `txt.js:24` needs the export gap repaired first, since `MakeDataTableReplyFn.js:50` is the only live caller of an exported member, and it asks for `makeDataTableReply`. Three helpers ask for `makeDataViewReply`, which `txt.js` does not export. `makeDataTableMessage` has no caller outside `txt.js`'s own export table, and `csv.js`'s `makeDataTableMessage` has none at all.

This is a reading, not a run. No `.txt` download was requested.

Corrected 2026-11-24 by `keeper-ae3`: the line number in the last paragraph above was wrong. `require("ae3/txt").makeDataTableReply` stands on that switch's `txt` arm at `:50`; the recorded `:52` is its `pdf` arm. Every other figure in this section was re-read and holds: the two `name` reads at `txt.js:15` and `:24` against 0 declarations in its 33 lines, the `csv.js` declaration at `:73` inside `:72` to `:149` against its reads at `:160`, `:161` and `:170`, the `pdf.js:78` and `html.js:169` declarations, and the six `xls.js` declarations at `:66`, `:247`, `:414`, `:422`, `:430` and `:436`.

## `skin-standard-xml/show.xsl.tpl` holds two live parse stops and removing the one at `:242` yields an unscrollable page

File: `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl`, 2654 lines, md5 `0d37ed9093d014306b2b056483c7786a`, byte-identical to the `ws-myx.ae3-devel` copy.

- Three `window.stop` calls sit at lines 207, 242 and 259. A brace scan puts 259 inside the `if(false)` block opened at 244 and closed at 263, so 207 and 242 are live and 259 is dead.
- An XML parser, not a reading, gives the guard of each live stop: 207 is `client/@ae3 = 'r'`, 242 is `client/@ae3 = 'true'`.
- Rendering the template through `xsltproc` shows which branch each input selects: `ae3="true"` gives 2 stops and 1 `.pg-root`, `ae3="r"` gives 1 stop and the `AAAA!` cover, and no `ae3` attribute gives 0 stops and 1 `.pg-root`.
- The stop truncates the document. In WebKit, a page whose stop sits mid-document reports `readyState=loading`, `bodyLen=103` and its after-marker absent, where the same page without the stop reports `complete`, `bodyLen=152` and the marker present. The real template behaves alike: with the stop, 4 body children and 0 `.pg-root`, `readyState=loading`; without it, 5 children, 1 `.pg-root`, `complete`.
- The page is revealed above the shell, as measured by hit-testing at the viewport centre: with the stop removed the topmost element is `DIV.pg-main`, under `DIV.pg-root`, and the branch's own cover div (`background-color:#aaa`, absolute, full viewport, no `z-index`) sits below both. A control gave that cover `z-index:1` and it then reported topmost, so the probe can report a cover on top.
- That page cannot scroll. The branch's style block at `:210-221` sets `height:100%` and `overflow:hidden` on `BODY#body`, so with 3109 px of content in `.pg-main` the document height stays 768 and `window.scrollTo(0,500)` leaves `scrollY` at 0. The same page with that one block replaced by a comment scrolls to 500 and reports `docScrollHeight=3194`.
- The deployed asset is this template: the served `!/skin/skin-standard-xml/show.xsl` (200, 91 450 bytes) equals the source template once whitespace inside tags is normalised, 91 157 bytes against 91 157. The control, `showAuth.xsl.tpl`, differs under the same normalisation.
- A guest cannot reach this page on `ndss002.ndm9.xyz`: `/`, `/?ae3=r` and `/?ae3=true` each answer 922 bytes with 0 `.pg-root`, while the asset itself answers 200. So a browser load of the shell branch needs a locally served or locally rendered page, which is how these measurements were taken.

Changed since: read 2026-11-24 18:24 +0200, and the working tree no longer holds the file these figures describe. They describe md5 `0d37ed9093d014306b2b056483c7786a`, which is the index's copy now.

- The working tree's `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` is 2665 lines and md5 `cfeee5c7948b464b72638beadd839214`, mtime `2026-11-24 02:43:46`. `git diff` against the index reads 13 lines added and 2 removed.
- Two `window.stop` calls stand, not three: `:207` and `:270`. The stop at `:242`, the one this heading is about, is gone, and `:270` sits inside the `if(false)` block opened at `:255`.
- The branch's own style block gained a flex column. `HTML#html, BODY#body` at `:212` still sets `height:100%` and `overflow:hidden`, and `#body > .pg-root .pg-main` at `:229` to `:232` adds `min-height:0` and `overflow:auto`. Whether the page scrolls under those rules was not re-measured.
- The cover's `cssText` at `:237` reads `position:relative;flex:0 0 auto;width:100%;height:1.833em;min-height:22px;background-color:#aaa;overflow:hidden`, where it read `position:absolute;...;height:100%;...` before.
- So the two browser conclusions above hold for md5 `0d37...` alone. Which page the working tree renders was not re-run, and this block claims nothing about it.
- The devel copy is byte-identical to neither. `/Users/myx/Workspaces/ws-myx.ae3-devel/source/ae3/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` is 2653 lines and md5 `e036074541104790ff4971d23cd99880`, `HEAD`'s own content, at mtime `2026-11-20 19:48:10`.

## `show.xsl.tpl` differs between `HEAD` and the working tree, and the section above describes the pre-commit content

Read 2026-11-17 10:11 to 10:21 +0200, in `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml`.

- `943a69a`, `2026-11-17 08:58:10 +0200`, author `Alex Kharichev <myx@myx.nz>`, subject `* no window.stop()`, removes one line at `@@ -239,7 +239,6 @@`. The removed line is `window.stop ? window.stop() : document.close();`.
- `HEAD` and `origin/master` are both `943a69a`, 0 commits apart, so the removal is pushed rather than local.
- `HEAD`'s copy of `ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` is 2653 lines with 2 `window.stop` calls, at lines 207 and 258, md5 `e036074541104790ff4971d23cd99880`.
- The working tree's copy is 2654 lines with 3 calls, at 207, 242 and 259, md5 `0d37ed9093d014306b2b056483c7786a`, mtime `2026-11-17 09:10:47`. That md5 is `HEAD~1`'s own, and `git status --short` reports ` M` on the file.
- The section above names that same md5 and the same 2654 lines, so it describes the content the commit removed. Its heading argues that removing the stop at `:242` yields an unscrollable page, and the commit that carries it removes that stop.
- The three built copies and the `ws-myx.ae3-devel` checkout still hold md5 `0d37ed9093d014306b2b056483c7786a` with 3 calls. The built copies carry mtime `2026-09-01 14:58:23`, so no rebuild has run since.

Which side is the ruling is the human-owner's to say. This section records the disagreement and settles neither side.

Read again 2026-11-17 11:43 +0200 in the same checkout, after the ruling of 09:06 the same day.

- The disagreement above is settled by that ruling: the stop at `:242` stays, the working tree's restored copy is the correct one, and the section before this one stands as it is written.
- Re-measured: the working tree's copy is still 2654 lines with 3 calls at 207, 242 and 259, md5 `0d37ed9093d014306b2b056483c7786a`, mtime `2026-11-17 09:10:47`, and `git show HEAD~1:` reproduces those bytes line for line.
- Re-measured: `HEAD`, `master` and `origin/master` are all `943a69a`, 0 commits apart.
- Also measured this pass: `acm-cvs/sys-current`, `ws-myx.ae3-devel/source/ae3` and `ws-2017/myx-work/source/ae3` each hold the same 2654 lines and md5, at mtimes `2026-09-01 14:58:23`, `2026-09-01 20:01:01` and `2026-09-01 20:01:01`.
- `task-20261116T1605Z` records that the project copy is the input a build reads, and the distro, axiom and release copies are its output. The restoration is uncommitted, so a build of this checkout carries the stop at `:242` today, while a fresh clone or any checkout of `943a69a` gets 2653 lines and no stop at `:242`.

Changed since: read 2026-11-24 18:24 to 18:28 +0200, same checkout. Four readings above no longer hold.

- `943a69a` is still `HEAD`, and `origin/master` is still `943a69a`, 0 commits apart.
- The working tree's `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` is now 2665 lines with 2 `window.stop` calls at `:207` and `:270`, md5 `cfeee5c7948b464b72638beadd839214`, mtime `2026-11-24 02:43:46`.
- md5 `0d37ed9093d014306b2b056483c7786a` is now the index's copy, not the working tree's. `git status --short` reports `MM` on the file, the restoration is staged as 1 line added against `HEAD`, and the working tree carries 13 lines added and 2 removed against the index.
- The `ws-myx.ae3-devel` checkout no longer holds it. `/Users/myx/Workspaces/ws-myx.ae3-devel/source/ae3/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` is 2653 lines, md5 `e036074541104790ff4971d23cd99880`, 2 calls, at mtime `2026-11-20 19:48:10` — `HEAD`'s content, not `HEAD~1`'s.
- The four built copies still hold md5 `0d37ed9093d014306b2b056483c7786a` with 2654 lines and 3 calls, but at mtime `2026-11-17 09:10:47`, not the `2026-09-01 14:58:23` recorded above. They are `acm-cvs/sys-current`, `acm-cvs/sys-release`, `ae3-share/ae3-distro/common/packages-all/ae3.sys.l2.tgt.xml` and `ae3-share/ae3-distro/common/ae3-data`.
- `/Volumes/ws-2017/myx-work/source/ae3/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/show.xsl.tpl` still holds md5 `0d37ed9093d014306b2b056483c7786a`, 2654 lines, 3 calls, mtime `2026-09-01 20:01:01`.

So the section above is right that a build of this checkout carries the stop at `:242` — the index holds it — and wrong that the working tree does. Since 2026-11-24 02:43 the working tree carries neither that stop nor the full-viewport cover, and the devel checkout has moved to `HEAD`'s content.

## The axiom's ae3.l2.xml nests three real directories deep (measured 2026-11-18)

The axiom's `ae3.l2.xml` is three real directories deep, and the third holds an older generation of the same module. Read-only survey, 2026-11-18 13:50 to 14:19 +0200. No build ran and no server ran.

`/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml` holds an `ae3.l2.xml` folder, and that one holds a third. All three are real directories. `find /Volumes/workspace/myx/acm-cvs/sys-current -type l` returns 0. `find` with that same `-type l` filter, run over `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml`, reports that project's own self-link, so the filter can report a link. The same walk without the type filter reaches 12 511 entries: 1347 directories and 11 164 files.

That corrects two sentences of "Symlinks in this project (measured 2026-11-10)" above. The axiom's 49 self-links are no longer there, and the 83 `ae3*` directories of the place hold 2 links rather than 1. The project's own link is still there, and so is the record of when it arrived.

- Each level's own files number 24, 24 and 23. Counted beneath each level: 71, then 47, then 23.
- Level 2 is a byte-identical duplicate of level 1, with no addition of its own.
- Level 1 held 4 entries when the section above measured it on 2026-11-10, and it holds 5 now. The entry that arrived is the nested folder. So the axiom's own nesting is later than that measurement.
- Level 3 differs from level 1 in three places. Two files differ, and `helper/InternMakeLoginOptionsFn.js` is absent.
- `acm-cvs/sys-release` holds the same three levels, at the same 71, 47 and 23.
- The staged `ae3-share/ae3-distro/common/ae3-data/resources/lib/ae3.l2.xml` holds them too, at the same counts.
- Level-1 directory mtimes are `2026-11-12 15:00` in `sys-current` and `2026-11-12 15:01` in `sys-release`. Every level-2 and level-3 directory under them reads `2026-11-18 08:57`, while the files inside keep `2026-09-01 15:20`.

The shape belongs to one module, and it does not recur. That was measured on 2026-11-18 14:44 to 14:54 +0200, over the same read-only trees.

- The place holds 83 top-level `ae3*` directories. `find ae3* -type l` over all of them returns 2 links, and both are this module's own self-link: one in `ae3.sys.pkg.l2.tgt.xml`, one in its `packages-all` copy. So the finder's known positive sits in its own result.
- The same walk with `-type d` instead of the link filter reaches 300 directories, bounded to the `resources/lib/` paths of those 83. So the walk covered a populated tree.
- `packages-all` holds 75 staged projects and exactly 1 symlink, and that link is this one. The project holding it is `ae3.sys.l2.tgt.xml`, so 1 of the 75.
- `sys-current` holds 27 module directories under its `resources/lib/`, and exactly one nests itself. `sys-release` holds 27 and one, and the staged `ae3-data` holds 19 and one. So no tree read here is free of it.
- A real-directory self-nesting under any `resources/lib/` path in those 83 occurs twice. `ae3-data`'s level 1 nests its level 2, and its level 2 nests its level 3. The two further starts the walk finds are the two links, which a real-directory test excludes.

So a repair of this shape has one target rather than a family, and pruning one tree alone leaves the loop to restore it.

Three steps make the loop, and each was read at its own line. The build copies the axiom into itself, one level per build.

- `ae3-share/ae3-distro/common/packages-all/ae3.sys.l2.tgt.xml/resources/lib/ae3.l2.xml/ae3.l2.xml` is a symbolic link, mtime `2026-11-06 07:52`, pointing at `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml`.
- `ae3-devel-tools/MAKE-AE3-DISTRO.xml:95` syncs `resources/**` from `packages-all` into `${distro}/common/ae3-data/`.
- `acm-devel-tools/EXPORT-MAKE-SYS-CURRENT.xml:489` and `:494` sync `${distro}/common/ae3-data/resources` into the axiom's own `resources/`.

An Ant `sync` follows a symbolic link unless it says otherwise, and neither builder sets `followSymlinks`. So the middle step copies the axiom's level 1 into `ae3-data` as a nested folder, and the last step copies that back into the axiom under `lib/ae3.l2.xml/`. Each build therefore carries whatever depth the axiom already had, plus the level it adds.

The dates fit. The axiom's level-1 directory reads `2026-11-12 15:00`, and its level-2 and level-3 directories read `2026-11-18 08:57`, which is a build. `make-ae3-distro.sh:22` copies with `rsync -rltoDCv`, whose `-l` keeps a link as a link, so the middle step's source keeps the shape that causes it.

`git status` in `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml` reports that project's own link untracked, and it is the same link shape, written in the same eight seconds on 2026-11-06.

Re-measured 2026-11-18 15:18 to 15:36 +0200, which changed five sentences.

- The populating call returns 12 511 entries, not 116 files.
- The link filter's control was a population, not a known positive. The project's own self-link is the known positive.
- The 300 is a `-type d` walk, not the link filter's reach.
- Both real self-nestings start at level 1 of `ae3-data` and at its level 2, not at levels 2 and 3.
- The `rsync` line is `make-ae3-distro.sh:22`, not `:66`.

## Five arms here require an ae3/xml module that no tree provides (measured 2026-11-18)

Five helper files of the axiom's `resources/lib/ae3.l2.xml/helper/` each carry this pair:

- `MakeDataFormReplyFn.js`
- `MakeDataTableReplyFn.js`
- `MakeMessageReplyFn.js`
- `MakeSelectViewReplyFn.js`
- `MakeSequenceReplyFn.js`

The second line of the pair differs by file. It calls `makeDataFormReply` in `MakeDataFormReplyFn.js`, `MakeSelectViewReplyFn.js` and `MakeSequenceReplyFn.js`. It calls `makeDataTableReply` and `makeMessageReply` in the two files named for those. All three nesting levels carry all five, so 15 sites.

No `ae3/xml` module exists in any tree read. The axiom's `resources/lib/ae3/` holds `xls.js`, `txt.js`, `pdf.js` and `html.js`, and no `xml.js`. The finder here is `find /Volumes/workspace/myx/ae3*/ae3-packages/*/resources/lib/ae3/<name>.js` over the 83. The four siblings are its control: it returns 1 file for each of `txt`, `xls`, `pdf` and `html`, and 0 for `xml`. No `package.json` in the place names `xml` in `provides`, against 69 `package.json` files found.

The place's own tree dropped these arms deliberately. Commit `a2f5774`, `2026-09-01`, `* XSL->XHTML`, deletes the `case "xml"` pair from `MakeSelectViewReplyFn.js` and its siblings. This project's `HEAD` and working tree each hold one arm, in `MakeMessageReplyFn.js` alone, behind a literal `if(false && ...)`. The axiom holds five at every level. So the axiom is a pre-`a2f5774` generation of this module.

The staged `ae3-data` copy disagrees with itself. Its level 1 holds the current one-arm generation, with `MakeSelectViewReplyFn.js` at md5 `5de289947d9948a6a1b08af54f91ce93`, which is `HEAD`'s. Its own level 2 and level 3 hold the stale five-arm generation.

So a request carrying `___output=xml` into this axiom throws on a missing module. The same request into a tree built from the staged level 1 misses the arm and falls through to the layout path. Neither was exercised. No request was made and no server was started.

Re-measured 2026-11-18 15:18 to 15:36 +0200. The pair's second line is not one call for all five files. The absence claim is now stated with a finder whose four siblings come back found.

## Which leg carries the fix, and what `overwrite` rewrites (measured 2026-11-18)

The flag belongs on the `ae3-data` leg, and the axiom leg's flag alone does nothing. Measured on Ant 1.10.17 at 20:15 to 20:17 +0200, on a three-stage model of this chain: the project tree, `rsync -rltoDC --delete` into `packages-all`, one `sync` into `ae3-data`, then one unflagged `sync` into the axiom. Three rounds per arm, the self-link carried in the project tree.

| Arm | Flag on | Axiom `ae3.l2.xml` entries after rounds 1, 2, 3 |
|---|---|---|
| none, the control | — | 2, 3, 4 |
| `ae3-data` leg | `MAKE-AE3-DISTRO.xml:131` | 1, 1, 1 |
| axiom leg | `EXPORT-MAKE-SYS-CURRENT.xml:494` | 2, 3, 4 |
| both legs | both | 1, 1, 1 |

A pre-nested model went from four entries to one in a single flagged round, where the no-flag control on the same pre-nest grew to five. So the flag prunes, and the first build after it lands is enough.

`ae3-data` nests on its own account, which the sections above record only as a copy of the shape. It holds four `ae3.l2.xml` entries today: level 1 at `2026-11-12 15:00`, level 2 at `2026-11-18 08:56`, and levels 3 and 4 at `2026-11-18 17:36`, all real directories. The `:131` flag is what stops that leg.

`overwrite="true"` on the `:489` sync rewrites exactly five files, measured against the live trees.

- The sync's 14 filesets provide 9684 relative paths, and the axiom's `resources/` holds 9672 files.
- 7952 match in size and mtime, 1715 are byte-identical and differ only in timestamp, and 5 differ in bytes.
- No destination file is older than its source, and none would be deleted.

The five are `MakeSequenceReplyFn.js`, `MakeDataFormReplyFn.js`, `MakeSelectViewReplyFn.js` and `MakeDataTableReplyFn.js` under `lib/ae3.l2.xml/helper/`, plus `lib/ae3.web/Share.js`. The four arm files are the stale generation this project's `a2f5774` deleted. `Share.js` is a different matter: the axiom's copy is the pre-`12099f7` error body, so that one file's replacement changes what a running server answers. Its record is `/Volumes/workspace/myx/ae3.sys.pkg.i3.web/MAGIC.md`.

The full measurement, with the chain model's arms and the per-path counts, is `/Volumes/workspace/myx/ae3-devel-tools/MAGIC.md`.

## This project test entry opens its output on the desktop (measured 2026-11-18)

`TestXml.java:33` calls `Engine.createProcess( file.getName(), null, file.getParentFile() )` unconditionally. The temp file is made at `:23` and `XmlFileTargetContext` renders into it at `:31`.

On macOS that method's own `:326` arm runs `/usr/bin/open`, so one window opens on the human-owner's desktop per run. No output of the run shows it.

**Do not run this entry as it stands.** Render through a sandbox copy with line 33 removed, or read the written file directly. Change only the sandbox copy.

The file is md5 `167692f05c6376e2b2ffdb4b955c6ce0` in `/Volumes/workspace/myx` and in `/Volumes/ws-2017/myx-work/source/ae3`. This project holds no `EXPORT-ALONE.xml`, so no export descriptor names `TestXml` as a main class.

The cross-cutting measurement, over all five render-target entries, is in `ae3.sys.pkg.l2.tgt.html/MAGIC.md`.

## The axiom's nest is four levels now, one more than the section above records (measured 2026-11-18)

The section above records three levels at 14:19. Re-read at 21:44 +0200, the same path is four real directories deep.

- `find /Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml -maxdepth 6 -name ae3.l2.xml` returns 4 entries. None is a link.
- `find` with the same bound returns 4 in `/Volumes/workspace/myx/acm-cvs/sys-release` and 4 in `/Volumes/workspace/myx/ae3-share/ae3-distro/common/ae3-data`.
- Mtimes in `sys-current`: level 1 `2026-11-12 15:00`, level 2 `2026-11-18 08:57`, levels 3 and 4 `2026-11-18 17:36`.
- Each level holds 5 entries, and the fourth holds 4. Level 1's `helper/` holds 21 files and level 4's holds 20.

So the nest grew by one level between those two readings, and nothing in either builder was changed to stop it. `followsymlinks` occurs 0 times in `/Volumes/workspace/myx/ae3-devel-tools/MAKE-AE3-DISTRO.xml`, counted at 21:29 +0200, where `includes=` occurs 51 times as the control. The fix and its two placements are `task-20261118T1540Z-ae3-builders-copy-the-link`.

The source of the growth is the project's own untracked self-link. `git -C /Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml status --short` reports `ae3-packages/ae3.sys.l2.tgt.xml/resources/lib/ae3.l2.xml/ae3.l2.xml` as untracked, and `readlink` on it gives `/Volumes/workspace/myx/acm-cvs/sys-current/resources/lib/ae3.l2.xml`. The tracked file in the same folder, `helper/MakeSequenceReplyFn.js`, appears in `git ls-files` as its control.

## An untracked probe folder under this project's skin reaches the next build (measured 2026-11-24)


`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/ae3-packages/ae3.sys.l2.tgt.xml/resources/skin/skin-standard-xml/test/` holds three probe files, and git tracks none of them.

- `band-shape-probe.js`, 2060 bytes, mtime `2026-11-24 02:43`.
- `check-bands.py`, 15964 bytes, mtime `2026-11-24 02:43`.
- `wk-paint.swift`, 3296 bytes, mtime `2026-11-21 16:34`.

`git ls-files | grep -c 'skin-standard-xml/test'` returns 0, where `git ls-files | grep -c skin-standard-xml` returns 30 as the control. `git status --short` lists the folder as `??`.

Both builders copy folders, never the tracked set, so the folder travels to the axiom at the next build.

- `make-ae3-distro.sh:13` lists sources with `find "$SRC_PATH" -maxdepth 2 -name ae3-packages`, and `:22` rsyncs them into `packages-all/` with `--delete`.
- `MAKE-AE3-DISTRO.xml:131` syncs this project's `resources/**` into `ae3-data/`.
- `EXPORT-MAKE-SYS-CURRENT.xml:494` syncs `ae3-data/resources` into `acm-cvs/sys-current/resources`.

Measured twice on 2026-11-24 between 18:45 and 18:54 +0200.

- `rsync -rltoDC --dry-run --itemize-changes` lists all three files. The same run drops `obj.o` and `core`, so its exclude list reads and still passes `.js`, `.py` and `.swift`.
- A scratch replication of `:131` and `:494` under Ant 1.10.17 carried all three into the final stage. The tracked `show.xsl.tpl` travelled in the same run as the positive control, and removing the folder left that file alone.

It has not shipped yet. `ls -d /Volumes/workspace/myx/acm-cvs/sys-current/resources/skin/skin-standard-xml/test` finds nothing, and `find` for `*.py` and `*.swift` under `acm-cvs/sys-current/resources` and `ae3-share/ae3-distro/common/ae3-data/resources` returns 0 entries.

A `test/` folder under a skin is not wrong by itself. `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.dhtml/ae3-packages/ae3.sys.l2.tgt.dhtml/resources/skin/skin-jsclient/test` is tracked, 39 files, and it sits in the axiom. This one is untracked and holds probe scripts.

How much of the place this reaches: four untracked entries sit under any `ae3-packages/` folder in the place, and all four are in this project, the three probe files and the self-link beside them. `git status --porcelain --untracked-files=all` was read in each of the 34 `ae3*` projects that have a `.git`. That sweep cannot answer for the other 49, which hold no `.git`, so no instrument here tells tracked from untracked in them. `ae3.test` and `ae3.system` are among those 49.

Two routes remove this folder, and which one is the owning member's call: delete the three files, or keep the probes outside `ae3-packages/`. `keeper-ae3` recorded the finding and left the files in place, having written none of them. `inquiry-20261124T1649Z-skin-probe-folder-will-ship` carries the question to `magic-coordinator`.

Changed since 2026-11-25 12:33 +0200: the route was chosen and taken. The three files are now in `/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/test/skin-standard-xml/`, outside every `ae3-packages` folder, and the `## The three probes now sit outside the shipping path` section below carries the before-and-after count.

## The whole build command, and what the publish stage does not do (measured 2026-11-24)

The build that carries a template change into an axiom and into the distro stage is one command, run from the legacy tools folder:

```
cd /Volumes/workspace/myx/ae3-devel-tools
ant -f /Volumes/workspace/myx/acm-devel-tools/EXPORT-MAKE-SYS-CURRENT.xml
```

It writes four trees, in this order: `ae3-share/ae3-distro/common/packages-all` (via `make-ae3-distro.sh:22`), `ae3-share/ae3-distro/common/ae3-data` (`MAKE-AE3-DISTRO.xml:131`), `acm-cvs/sys-current` (`EXPORT-MAKE-SYS-CURRENT.xml:489`), and the publish stage `ae3-local-protected/resources/skin/skin-check-things/$files/distro/ae3` (`EXPORT-MAKE-SYS-CURRENT.xml:167`). It does not touch `acm-cvs/sys-release`.

- The publish stage is a folder on this machine. No builder in either file carries it further: `grep -c git` is 0 in all three builder files, and `EXPORT-MAKE-SPREAD.xml`, the only named carrier, exists nowhere on disk. So a host running `bin/upgrade` from `https://myx.co.nz/distro/ae3/` reads whatever that URL last held, not this build.
- The devel workspace has its own twin builders, `util.repository-ae3/builders/source-process/2201-ae3-packages.sh` and `2901-make-ae3-share.sh`. `2901` writes into `$MMDAPP/output/ae3-share/ae3-distro/common`, then copies `/Volumes/workspace/myx/ae3-share/ae3-distro/common/` over it. So the legacy build above is the source of truth for both, and a devel-side run republishes the legacy output rather than rebuilding it.
- Put the exclusions in place before the build and take them out after. A folder moved out of `ae3-packages/` is absent from all four trees; restoring it puts the next build back where it started.

## The three probes now sit outside the shipping path (measured 2026-11-25)

`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.xml/test/skin-standard-xml/` holds `band-shape-probe.js`, `check-bands.py` and `wk-paint.swift`. They were moved there at 12:33 +0200 on `magic-coordinator`'s route in `inquiry-20261124T1940Z-move-the-three-probes-out`, and the folder they left was removed as empty.

- Each file's md5 is unchanged by the move: `2dcd4673f0fbea4b0a06b92e3a1ef349`, `9e64b43af7634039bc376a239a471903` and `8fe6ea1b2ed127756cc551d52feef1cc`.
- `git status --porcelain --untracked-files=all` lists them under `test/skin-standard-xml/`, where it listed them under `ae3-packages/.../test/` before.
- `test/` is outside every `ae3-packages` folder, so `make-ae3-distro.sh:13`'s `find "$SRC_PATH" -maxdepth 2 -name ae3-packages` never reaches it. No `fileset` in `MAKE-AE3-DISTRO.xml` names a project `test/` folder, and the 94 entries resolve to `bin/`, `ae3-packages/`, `packages-all/` and `common/` paths alone.

The measurement is an A/B on one command, same argv and same scope, before and after the move: `rsync -rltoDC --dry-run --itemize-changes --delete --chmod=ug+rw --omit-dir-times <project>/ae3-packages/ <target>/`.

- Before, at 12:24: 85 itemized lines, the three probes listed at `:70` to `:72`.
- After, at 12:39: 81 itemized lines, 0 lines naming any of the three.
- `resources/skin/skin-standard-xml/show.xsl.tpl` is the positive control and travels in both runs, at `:40` each time, so the exclude list passes the three extensions without hiding the file beside them.
- The same grep over `$P/test/` still finds all three, so the instrument reads when the strings are present.

The wider bound, after the move only: the builder's whole source list is 56 `ae3-packages` folders, and the same dry run over all 56 itemizes 7017 lines with 0 naming the three. The before-figure is the single project's 85, so that pair is not itself an A/B on the whole place.

The earlier section records the tree as it stood at 18:45 on 2026-11-24, when the three travelled; this one records where they are now.

## The four data-view reducers left this skin for the format modules, changed 2026-11-25

The four `ReduceDataViewGrid*Fn.js` files are gone from `ae3-packages/ae3.sys.l2.tgt.xml/resources/lib/ae3.l2.xml/helper/`, and each now lives in its own format module.

- `ae3/xls`, `ae3/txt`, `ae3/pdf` and `ae3/html` each export it as `reduceDataViewGrid`.
- `MakeDataViewReplyFn.js` keeps its four `___output` arms and requires each reducer inside its own arm, not at the top of the file. A top-of-file require of `ae3/xls` would load jxl on every skin load, which is the coupling `ae3.sys.pkg.l2.tgt.xls/CLAUDE.md` records the module avoiding.
- The three modules that answer their own `makeDataViewReply` are `xls.js`, `txt.js` and `pdf.js`. `html.js` exports the reducer alone, since no helper asks it for a reply.
- The three `require("ae3/...").makeDataViewReply` call sites in `MakeSelectViewReplyFn.js`, `MakeSequenceReplyFn.js` and `MakeDataFormReplyFn.js` were left unchanged, and the member they ask for now exists.

The section above, "The three live `ae3/txt` call sites ask for a member it does not export", states the gap as it stood. This change closes it by `magic-coordinator`'s Option B ruling of 2026-11-25 13:20 +0200 on `task-20261124T1826Z-build-per-module-dataviewreply`.

## The served name comes from the layout on the txt leg and from the walk's own request on the xls and pdf legs (measured 2026-11-25)

`makeDataViewReply` is exported by `txt.js`, `pdf.js` and `xls.js`, and the three do not name their download by one rule.

- `txt.js:88` to `:96` reads `const name = layout.name || 'data-view'` and passes `name + ".txt"` to `ae3.Reply.binary`. Run under JavaScriptCore against the file as it stands, a select-view named `hosts` served `hosts.txt`, the same layout unnamed served `data-view.txt`, and a data-form named `hosts` served `hosts.txt`, each `final true` with one reply built. The control, a stub reading none of its fourth argument, answered `undefined`, so the readings come from the file and not from the stub.
- `pdf.js:8` to `:13` and `xls.js:11` to `:16` build their reply from a `SimpleServeRequest` whose resource identifier is `/document.pdf` and `/document.xls`. `makeDataViewReply` returns that reply unchanged, so the download carries the walk's name whatever `layout.name` says.

So a layout named `hosts` downloads as `hosts.txt`, `document.pdf` and `document.xls`. Serving `hosts.xls` needs the module to read `getBinary()` off the walk's reply and build its own through `ae3.Reply.binary`. The xls leg was measured able to do that on 2026-11-25; the pdf leg is unmeasured, because `PdfTargetReplyContext` needs `org.bouncycastle.tsp.TimeStampToken` and no jar in this tree carries it.

Two readings, no request: no `.txt`, `.xls` or `.pdf` download was asked of a live server, and the reduction-to-bytes walk was exercised in a script, not by a booted module. The runnable probe is `naming-probe.sh`, beside the earlier `byte-path-probe.sh`.

## The bare `name` in `ae3/txt` now throws on the live call path, and it is measured rather than read (2026-11-25)

Superseded, one section below, by `The bare `name` in `ae3/txt` throws in JavaScriptCore, and AE3's own engine is unmeasured (2026-11-25)`. This heading overstates its own case: the run was a script, not a request, and JavaScriptCore is not AE3's engine. The section below carries the measurement and its bound.

## The bare `name` in `ae3/txt` throws in JavaScriptCore, and AE3's own engine is unmeasured (2026-11-25)

The section above, `ae3/txt and ae3/csv read a bare name that no function declares (measured 2026-11-10)`, closes with "This is a reading, not a run." It is measured now, in two engines, and the two disagree.

`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.text/ae3-packages/ae3.sys.l2.tgt.text/resources/lib/ae3/txt.js` is 105 lines, md5 `5aad2141247fe09f0c94b2befe0bf39d`. Its reads of `name` are at `:15` in `makeDataTableMessage` and `:24` in `makeDataTableReply`, and it declares `name` only inside `makeDataViewReply` at `:89`. `csv.js:73` declares it inside `makeDataTableText`, and its own reads at `:160`, `:161` and `:170` sit below that function.

- **AE3's own engine reads it as `undefined`.** Measured at 16:05 +0200 on 2026-11-25 through the engine's compiler in JDK 25.0.2: `typeof name` is `undefined` and `name + '.txt'` is `undefined.txt`. The controls are `typeof Format` and `typeof FormatAPI` answering `object`, and the global table is five names at `ThreadBootAE3.java:372` to `:378`. The full record is in `/Volumes/workspace/myx/ae3.sys/MAGIC.md`.
- **A standard engine throws.** The same two functions, lifted out and run under JavaScriptCore, each threw `ReferenceError: Can't find variable: name`. A bare read of `name` in the same scope threw the same error as the control, so the harness answers the file and not itself.

AE3's own engine decides, so the defect is a wrong download name and not a failed request: `?___output=txt` on a data-table layout would serve `undefined.txt`. That is still a defect, and `MakeDataTableReplyFn.js:50` is a live call site, so it is one request away. Only the failure mode changed.

The 2026-11-25 per-module change did not touch the older function, and its own `makeDataViewReply` declares its `name` and is unaffected. Repairing it is a code edit in this project, outside the scope of the build that closed `task-20261124T1826Z-build-per-module-dataviewreply`.

## The bare `name` in `ae3/txt` serves `undefined.txt` in AE3's engine and throws in a standard one (measured 2026-11-25)

The section above, `ae3/txt and ae3/csv read a bare name that no function declares (measured 2026-11-10)`, closes with "This is a reading, not a run." It is measured now, in two engines, and the two disagree.

`/Volumes/workspace/myx/ae3.sys.pkg.l2.tgt.text/ae3-packages/ae3.sys.l2.tgt.text/resources/lib/ae3/txt.js` is 105 lines, md5 `5aad2141247fe09f0c94b2befe0bf39d`. Its reads of `name` are at `:15` in `makeDataTableMessage` and `:24` in `makeDataTableReply`, and it declares `name` only inside `makeDataViewReply` at `:89`. `csv.js:73` declares it inside `makeDataTableText`, and its own reads at `:160`, `:161` and `:170` sit below that function.

- **AE3's own engine reads it as `undefined`.** Measured at 16:05 +0200 through the engine's compiler in JDK 25.0.2: `typeof name` is `undefined`, and `name + '.txt'` is `undefined.txt`. The controls are `typeof Format` and `typeof FormatAPI` answering `object`, and the global table is five names at `ThreadBootAE3.java:372` to `:378`. The full record is in `/Volumes/workspace/myx/ae3.sys/MAGIC.md`.
- **A standard engine throws.** The same two functions, lifted out and run under JavaScriptCore, each threw `ReferenceError: Can't find variable: name`. A bare read of `name` in the same scope threw the same error as the control, so the harness answers the file and not itself.

AE3's own engine decides, so the defect is a wrong download name and not a failed request: `?___output=txt` on a data-table layout would serve `undefined.txt`. That is still a defect, and `MakeDataTableReplyFn.js:50` is a live call site, so it is one request away. Only the failure mode changed.

The 2026-11-25 per-module change did not touch the older function, and its own `makeDataViewReply` declares its `name` and is unaffected. Repairing it is a code edit in this project, outside the scope of the build that closed `task-20261124T1826Z-build-per-module-dataviewreply`.
