# Jaskaran Singh: personal website

Plain HTML and CSS, made by one Python script with no dependencies.

- **Homepage:** edit `PROJECTS` and `HOME` in `build.py`.
- **Write-ups:** one file each in `content/`. Copy one to start a new post; the filename becomes the address. A `url:` line makes it a link to a post on another site.
- **Build:** run `python3 build.py`. It rewrites the homepage, `writing/`, `feed.xml` and `sitemap.xml`. Add `--og` to redraw the link preview images (needs Chrome).
- **After a deploy:** `python3 build.py --ping` tells Bing and other IndexNow search engines about the pages.
- **Preview:** run `python3 preview.py`, then visit http://127.0.0.1:4181.

Commit the built files too: Vercel serves them as they are. Redirects for old addresses are in `vercel.json`.

The night scene on the homepage is drawn by `scene.py` (needs numpy and Pillow).
