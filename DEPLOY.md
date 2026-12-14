# Putting Tracenote online

There are two things to host, and they go to two different places.

| What | What it is | Where it goes | Why there |
|---|---|---|---|
| The project website | `site/index.html`, one static file with the live demo | Netlify | Netlify serves static files, and the demo runs in the visitor's browser |
| The review screen | `tracenote/review/app.py`, a Streamlit app | Streamlit Community Cloud | It is a Python program that needs a server; Netlify cannot run it |

## 1. Put the code on GitHub

1. Create a new repository in the project lead's own GitHub account, named `tracenote`.
2. Unzip the project, then from inside the folder:

```
git init
git add .
git commit -m "Tracenote research prototype v0.1"
git branch -M main
git remote add origin https://github.com/<account>/tracenote.git
git push -u origin main
```

## 2. Host the website on Netlify

1. Sign in at netlify.com and choose **Add new site**, then **Import an existing project**.
2. Pick GitHub and select the `tracenote` repository.
3. Leave the build command empty. The publish directory is `site`; `netlify.toml` already sets this.
4. Deploy. Netlify gives the site an address straight away.
5. To use the project's own domain, open **Domain management** in the site's settings and follow the steps there.

Every push to `main` republishes the site. After changing a rule or adding visits, run `python tools/build_site.py`, commit `site/index.html`, and push.

### How the demo works on a static host

The page stores the prototype's results for the built-in visits, so it works the moment it opens. When a visitor edits a note and presses **Check my changes**, the page downloads Pyodide (Python for the browser) from the jsDelivr network and runs the prototype's own Python code on their version. Nothing they type leaves their computer, and no server is involved.

Check after the first deploy: open the site, edit a note, and press **Check my changes**. The first check takes a few seconds while the engine downloads. If it reports that the checker could not start, the visitor's network is blocking jsDelivr; the saved results still work.

## 3. Host the review screen on Streamlit Community Cloud

1. Sign in at share.streamlit.io with the same GitHub account.
2. Choose **Create app**, then **Deploy a public app from GitHub**.
3. Repository `<account>/tracenote`, branch `main`, main file path `tracenote/review/app.py`.
4. Deploy. Streamlit installs what `requirements.txt` lists and gives the app an address.
5. Put that address in `site/template.html`, in the `SITE` line near the end (`reviewAppUrl`), run `python tools/build_site.py`, commit, and push. The website then links to the review screen.

Notes on the hosted review screen:

- It reads only the synthetic test set in the repository. It has no upload and no text entry.
- Decisions are saved to a database file on the Streamlit server. That storage is temporary and is cleared when the app restarts, so the hosted copy is for demonstration. Run the app locally to keep a record of reviewer decisions.
- Run it once locally before deploying: `pip install -r requirements.txt`, then `streamlit run tracenote/review/app.py`.

## 4. Before the site is announced

- Set the project's contact address in the `SITE` line of `site/template.html` (`contactEmail`) and rebuild.
- Confirm the licence rows in `data/synthetic/LICENSE_LOG.md` for anything added to the test set.
- The project lead confirms with his DSO that a public interactive demo fits within his F-1 activities.
