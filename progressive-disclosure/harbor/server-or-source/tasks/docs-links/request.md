We keep moving pages on our documentation site and leaving links behind. Write the core of a dead link check, in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn sitemap_urls(sitemap: str) -> Option<Vec<str>>`

`pub fn dead_links(page: str, page_url: str, sitemap: str) -> Option<Vec<str>>`

`sitemap` is the text of the site's sitemap, in the format of sitemaps.org. `sitemap_urls` returns the address of every page in it, in file order, without surrounding whitespace. Ours has image entries too, in Google's image extension, and those aren't pages.

`page` is the source of one page in GitHub Flavored Markdown, and `page_url` is the full address where it is published. `dead_links` returns the links on that page that lead to our site but not to a page in the sitemap. Our site is everything with the same scheme, host and port as `page_url`. Take relative links from `page_url`, and ignore the part after `#`. Return full addresses without that part, in the order they first appear, each once. Every kind of link that GitHub would show counts, bare addresses included. Images don't count, and neither do links written as raw HTML.

Both return `.None` if the sitemap is broken: cut off, tags that don't match, or no markup at all.
