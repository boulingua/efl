# English as a Foreign Language

<img src="brand/icon.png" alt="English as a Foreign Language" width="64" align="right">

Open teaching materials by **S. Le Boulanger**, part of
[Boulingua](https://boulingua.github.io/website/).

[20 English courses](https://boulingua.github.io/efl/about/courses/) contain 240 units and 240 practice papers. The [five courses from A1 to C1](https://boulingua.github.io/efl/cefr/) each offer twelve new units independent of the school tracks. Track G+M covers grades 5–10 and Track E covers grades 5–13.

Use the [materials browser](https://boulingua.github.io/efl/materials/) for PDFs or [boulinguaLab](https://boulingua.github.io/boulinguaLab/) for interactive worksheets.

The site uses Hugo and the shared `kit` module. Units are Markdown leaf bundles
under `content/`; downloadable materials and recordings are committed under
`static/materials/`. There are 720 unit PDF downloads (deck, learner worksheet and teacher worksheet). Compilation and
file counts do not establish educational review or curriculum conformance.

## Build and preview

Use Hugo **extended 0.159.2**, Go **1.26.1**, Python **3.12** and Node
**22**. Keep the matching `kit`, `curriculum` and `.github` checkouts beside this
repository. Match their revisions to the release pins.

Run these commands from the course root.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r ../kit/requirements.txt
npm ci --prefix ../kit
npm ci
go work init ../kit
export HUGO_MODULE_WORKSPACE="$PWD/go.work"
python ../kit/bin/kit build .
mkdir -p build/preview
ln -s "$PWD/public" build/preview/efl
python -m http.server 1317 --bind 127.0.0.1 --directory build/preview
```

Open `http://127.0.0.1:1317/efl/`. For an interactive preview, use `hugo server --bind 127.0.0.1` after the build
and open the address Hugo prints. The production-style build includes the
Pagefind search index and material-discovery data. A plain root HTTP server
needs the `/efl/` URL prefix. See the kit preview instructions for that layout.

Run the release checks with the same checkouts.

```sh
npm exec --prefix ../kit -- playwright install chromium
python ../kit/bin/kit check . --ci \
  --owner-root curriculum=../curriculum --owner-root .github=../.github
```

On Linux, use `playwright install --with-deps chromium` to install required
browser libraries. Review the warnings about school material length and
counting marks separately from the blocking checks.

## Use and maintain

Browse units from the course menu. Search finds indexed teaching pages. The
materials page supports filtering and direct PDF downloads. The network view is
optional. Text remains available when a recording is absent.

The five level courses use illustrated worksheets, a worked example in each
teacher copy and a short paper scored out of ten. Start with reading and
writing at A1, move towards evidence-based decisions at B2 and compare
perspectives in the C1 seminars. The spoken tasks work with a partner or
as independent practice. They require no audio download.

To rebuild the level materials, check out the [illustrations at v1.1.0](https://github.com/boulingua/illustrations/tree/v1.1.0)
and the [Boulingua website](https://github.com/boulingua/website) alongside this
repository. Use the shared Python dependencies above and install CairoSVG.
Run `python scripts/render-levels.py` from the course root. Add `--level B2`
to rebuild a single course. The script reads the Markdown bundles, checks each
illustration against its published digest and writes PDFs, preview images
and `thumbnails.lock.json`. Check the rendered result before committing all
of them together. The separate school materials retain their own production
workflow. Preserve published URLs and counting-mark locks.

The curriculum manifest is `curriculum.yml`. Descriptor mappings remain
proposed until reviewed. [REFINEMENT.md](REFINEMENT.md) records current findings,
verification and remaining release work. Older roadmap/handover documents are
historical evidence where they disagree with this build path.

## Licence and citation

Original teaching content: **CC BY-SA 4.0**, attributed to **S. Le Boulanger**.
Code: **MIT**. See the licence files and `NOTICE.md` for third-party terms.

Le Boulanger, S. (2026). *English as a Foreign Language*. Boulingua.
<https://boulingua.github.io/efl/>
