# gpedia — look up Grokipedia articles from the terminal

Ask for a topic and gpedia prints the [Grokipedia](https://grokipedia.com) article as terminal text, markdown, or JSON. It calls Grokipedia's public page API. No account and no extra Python packages.

gpedia is not affiliated with xAI or Grokipedia. Those endpoints are public and undocumented, and they can change.

## Installation

Requires Python 3.8 or newer. Uses only the standard library.

```bash
git clone https://github.com/utrumsit/gpedia.git
cd gpedia
ln -s "$(pwd)/gpedia" ~/.local/bin/gpedia
```

Or copy the script onto your `PATH`:

```bash
cp gpedia /usr/local/bin/
```

### Optional: glow

[glow](https://github.com/charmbracelet/glow) renders markdown in the terminal and pages it.

```bash
brew install glow
```

## Usage

```bash
# Basic lookup
gpedia stoicism

# Lowercase and multi-word titles are resolved to Grokipedia's slug
gpedia "marcus aurelius"
gpedia "quantum mechanics"

# Render with glow
gpedia stoicism --glow
gpedia "Marcus Aurelius" --glow

# Raw markdown (pipe to any renderer)
gpedia stoicism --markdown
gpedia stoicism -m | glow -p

# About 500 words
gpedia philosophy --short

# Include the reference list
gpedia "Marcus Aurelius" --refs

# JSON for scripts
gpedia stoicism --json
gpedia "ancient rome" --json | jq .word_count

# First N characters of the article
gpedia "world war 2" --truncate 5000
```

## Options

| Flag | Description |
|------|-------------|
| `--glow`, `-g` | Render with the glow pager (`glow` must be on `PATH`) |
| `--markdown`, `-m` | Output markdown. With `--refs`, append a reference list |
| `--json` | Output JSON (`title`, `content_markdown`, `word_count`, `references`, …) |
| `--refs` | Include references in text, markdown, and glow output |
| `--short` | Keep about the first 500 words |
| `--truncate N` | Keep the first N characters. Overrides `--short` when both are set |
| `--api` | `grokipedia` (default), `fork`, or `original` |

## Output

- **Default**: Title, URL, word count, and the article with ANSI headings and italics.
- **`--glow`**: The same article in a glow pager (`q` quits).
- **`--markdown`**: Markdown. Inline citations are numbered in the order they appear. Relative image files (they are not publicly served) become captions. Infobox markup is omitted.
- **`--json`**: The article fields above. `word_count` and `content_*` reflect `--short` or `--truncate`.

A missing article exits 1 and, when search responds, lists similar titles on stderr.

## API

Default lookups call Grokipedia directly:

- `GET https://grokipedia.com/api/page-preview?slug=…` for the article (markdown, citations, stats)
- `GET https://grokipedia.com/api/full-text-search?query=…` when the slug is not a straightforward capitalization or Roman-numeral variant (`catch 22` → `Catch-22`)

Slugs are case-sensitive. `stoicism` is not a page; `Stoicism` is. When two casings both exist (`Quantum_mechanics` and `Quantum_Mechanics`), gpedia keeps the one with more views.

`--api fork` calls the optional scraper at `https://grokipedia-api-gamma.vercel.app`, from [utrumsit/grokipedia-api](https://github.com/utrumsit/grokipedia-api) (a fork of [jasonniebauer/grokipedia-api](https://github.com/jasonniebauer/grokipedia-api)). That deployment is still up, but as of December 2026 it mixes page-layout notes into the article text and returns no references. Prefer the default.

`--api original` is `https://grokipedia-api.vercel.app`, which currently answers `402 DEPLOYMENT_DISABLED`.

## Development

```bash
python3 -m unittest test_gpedia.py
```

Unit tests do not touch the network. A live check is `gpedia stoicism --short`.

## License

MIT. Copyright (c) 2026 Karl Schudt. See [LICENSE](LICENSE).
