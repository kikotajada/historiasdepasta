# historiasdepasta.es

Website for the YouTube channel **Historias de Pasta**. Plain static HTML and CSS, served by **Netlify** (production branch `main`). Netlify serves the `public/` folder as-is, plus two small functions in `netlify/functions/`. The only build step bundles `templates/` for those functions.

## Structure

Everything the public sees lives in `public/`. Paths below are inside it.

| Path | What it is |
|---|---|
| `index.html` | Home: hero, latest video, Shorts, calculator teaser, characters |
| `videos/` | All videos and Shorts |
| `calculadora-libertad-financiera/` | Financial freedom calculator (Spanish by default, English toggle) |
| `sobre/` | About the channel and the characters |
| `aviso-legal/`, `privacidad/` | Legal pages |
| `404.html` | Not-found page |
| `_headers` | Security and caching headers (Netlify reads the same format) |
| `css/site.css` | Shared styles. Colours and fonts follow `assets/brand/brand.md` |
| `img/` | Web-sized WebP copies of the brand images |
| `assets/brand/` | Original brand files. Source of truth; don't edit or redraw |

The header and footer are repeated in every page. If you change one, change it everywhere (search for `site-header` / `site-footer`).

## Still to fill in

Nothing pending. The contact email (kikotajada@gmail.com) appears in `aviso-legal/` and `privacidad/`; update both if you switch to an @historiasdepasta.es address.


## Adding a video or Short

You don't, by hand. The video lists on the home page and on `videos/` are generated from `data/videos.json` by `scripts/build_videos.py`, and a weekly scheduled task refreshes that file from YouTube (via vidIQ), rebuilds and pushes to `main`.

- `data/videos.json`: what is on YouTube (`long` and `shorts`, each with id, title, published, duration). Rewritten by the weekly refresh.
- `data/video-overrides.json`: hand-curated extras the refresh never touches: a nicer `title`, a `desc` for long videos, a local cover `img`, or `hide: true`.
- The script only writes between the `<!-- videos:long -->`, `<!-- videos:shorts -->`, `<!-- home:feature -->`, `<!-- home:long -->` and `<!-- home:shorts -->` markers. Don't remove them.
- Run `python3 scripts/build_videos.py` after editing either JSON file (`--check` only reports). Thumbnails come from YouTube (`i.ytimg.com`) unless an override sets `img`; untitled uploads ("9 October 2026") and duplicate titles are skipped.

## Paid kits and download pages

The download links of the paid kits are **not** in `public/`, so nobody can grab them for free. They live in `templates/gracias-<kit>.html`, and `netlify/functions/gracias-<kit>.mjs` serves that page only when the URL has a Stripe Checkout session ID that Stripe confirms as paid (logic in `src/gracias.js`). Anyone else gets a "this page is for buyers" message with the contact email.

- Each Stripe Payment Link must redirect after payment to `https://historiasdepasta.es/<kit>/gracias?session_id={CHECKOUT_SESSION_ID}` (exactly like that; Stripe fills in the ID).
- Netlify needs the environment variable `STRIPE_KEY` (mark it secret): a Stripe restricted key with read access to Checkout Sessions only. Optional `PLINK_<KIT>` variables (e.g. `PLINK_KIT_COMPRAR_PISO = plink_…`) stop one kit's payment from unlocking the other.
- New kit: copy a template and a function in `netlify/functions/`, rename (the template's export name is its filename in camelCase), change the links and text, set its Payment Link redirect as above.

## Hosting (Netlify)

Netlify site connected to this GitHub repo. `netlify.toml` sets everything: publish folder `public`, build command `node scripts/build-templates.mjs`, functions in `netlify/functions`, and `www` redirecting to the bare domain. Every push to `main` deploys; other branches and pull requests get deploy previews.

Why not Cloudflare: Spanish ISPs block shared Cloudflare IP ranges during LaLiga matches, so the site went down for Spanish visitors at weekends. The domain's DNS still sits in Cloudflare, but the records for the site are **DNS only** (grey cloud), so traffic goes straight to Netlify.

`functions/` holds the old Cloudflare Pages Functions, kept only while the Pages project is the rollback. Delete it (and the Pages project) once Netlify has run fine for a week.

To test locally: `npx netlify-cli dev` from the repo root (needs `STRIPE_KEY` in a local `.env` to unlock the download pages).
