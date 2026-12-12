# Tarikhology RSS bridge

A small, free RSS 2.0 bridge for Tarikhology's public library, which does not
publish a native RSS feed.

## Feed URL

After the first successful GitHub Actions run, subscribe in NetNewsWire to:

`https://raw.githubusercontent.com/zaidkhan005/tarikhology-rss/main/feed.xml`

## How it works

- GitHub Actions checks the public library page every 12 hours.
- It discovers public essay links and reads each essay's title and short
  description.
- It writes `feed.xml` containing titles, links and short descriptions only.
  Article text remains on Tarikhology's website.
- The workflow commits changes so the raw GitHub URL always serves the latest
  feed.

The feed includes existing library essays on its first run. New essays are
picked up when Tarikhology adds them to its library page.

## Run manually

Open the repository's **Actions** tab, select **Update Tarikhology RSS**, and
choose **Run workflow**.

## Notes

- Public repository; no server or paid hosting required.
- Checks run in GitHub's cloud. No computer needs to remain on.
- The scraper intentionally fails rather than replacing the feed with an empty
  file if the library layout changes or no article links can be found.
