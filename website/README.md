# ConnectOS website

The project website, a static site for GitHub Pages. No build step,
no frameworks, no external requests (no web fonts, trackers or CDNs).

| file | purpose |
|---|---|
| `index.html` | the page |
| `css/site.css` | ConnectOS Glass for the web (colours from `branding/glass/tokens.json`) |
| `js/status.js` | **development status and downloads: edit this as the project moves** |
| `js/site.js` | theme switch, mobile menu, scroll reveal, renders `status.js` |
| `assets/` | logo, favicons, social preview (`build-assets.sh` regenerates them from `branding/logo/`) |
| `404.html`, `robots.txt`, `sitemap.xml`, `.nojekyll` | GitHub Pages extras |

## Updating the status

Edit `js/status.js`: change a stage's `state` (`done`, `progress`,
`written`, `planned`) and `detail`, and bump `updated`. Mark a download
`available: true` (with `url`, `size`, `sha256`) **only** once the ISO is
attached to a GitHub Release. Until then the page shows it as not available.

## Previewing locally

```sh
cd website && python3 -m http.server 8080 --bind 127.0.0.1
```

then open http://127.0.0.1:8080/.

## Deployment

`.github/workflows/pages.yml` publishes this folder. It does nothing until
GitHub Pages is turned on in the repository settings with source
"GitHub Actions". The site will then be at
https://connect55555.github.io/ConnectOS/.
