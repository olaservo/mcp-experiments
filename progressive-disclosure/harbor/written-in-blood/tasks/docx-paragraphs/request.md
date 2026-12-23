People upload Word files to our search page, and the index needs plain text. Write the extraction in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn paragraphs(docx: Vec<u8>) -> Vec<str>`

`docx` is the content of a `.docx` file, with its main document part in the usual place. Return one string per paragraph (`w:p`), in document order, and an empty string for an empty paragraph. A paragraph's text is the content of its `w:t` elements put together exactly as written, with the usual `&amp;` style escapes turned back into characters. A `w:tab` inside a run (`w:r`) is a tab character and a `w:br` is a line feed. Everything else in the file is not text: tab stop settings, deleted passages (`w:delText`), field codes and the white space between elements.

If the file is damaged or is not a Word document, return an empty list.
