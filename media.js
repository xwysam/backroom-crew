// The Mac's own readers (Vision and PDFKit), nothing leaves this computer. Job file: {"lang":"en","pictures":[..],"pdf":"","out":"","max":30}. Prints one JSON line, the same as media.ps1.
ObjC.import('AppKit'); ObjC.import('PDFKit'); ObjC.import('Vision');
const TAG = { en: 'en-US', 'zh-CN': 'zh-Hans', zh: 'zh-Hans', 'zh-TW': 'zh-Hant', ja: 'ja-JP', ko: 'ko-KR', es: 'es-ES', fr: 'fr-FR', de: 'de-DE', pt: 'pt-BR' };
function save(img, f) {
  const rep = $.NSBitmapImageRep.imageRepWithData(img.TIFFRepresentation); return rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $()).writeToFileAtomically(f, true);
}
function words(f, lang) {
  const q = $.VNRecognizeTextRequest.alloc.init; q.recognitionLevel = 0; q.usesLanguageCorrection = true;
  const l = [TAG[lang] || 'en-US']; if (l[0] != 'en-US') l.push('en-US'); q.recognitionLanguages = $(l);
  const h = $.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(f), $({})); if (!h.performRequestsError($([q]), null)) return '';
  const o = [], r = q.results; for (let i = 0; i < r.count; i++) { const c = r.objectAtIndex(i).topCandidates(1); if (c.count) o.push(ObjC.unwrap(c.objectAtIndex(0).string)); } return o.join('\n');
}
function run(argv) {
  const j = JSON.parse(ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(argv[0], $.NSUTF8StringEncoding, null))), r = { pages: 0, pictures: [], text: {} };
  if (j.pdf) {
    const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(j.pdf));
    if (!d.isNil()) { r.pages = Number(d.pageCount);
      for (let i = 0; i < Math.min(r.pages, j.max); i++) {
        const p = d.pageAtIndex(i), b = p.boundsForBox(1), s = p.rotation % 180 ? [b.size.height, b.size.width] : [b.size.width, b.size.height], k = 1500 / Math.max(...s), f = j.out + '/page-' + String(i + 1).padStart(3, '0') + '.png';
        if (save(p.thumbnailOfSizeForBox($.NSMakeSize(s[0] * k, s[1] * k), 1), f)) r.pictures.push(f); } } }
  for (const f of [...j.pictures, ...r.pictures]) try { r.text[f] = words(f, j.lang); } catch (e) { r.text[f] = ''; }
  return JSON.stringify(r);
}
