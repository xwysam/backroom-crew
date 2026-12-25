// Backroom Crew for Mac: one app that installs everything for this user only, then starts and stops the desk. The same steps as installer/BackroomCrew.cs.
import AppKit
import UserNotifications
import WebKit

func env(_ k: String, _ d: String) -> String { let v = ProcessInfo.processInfo.environment[k] ?? ""; return v.isEmpty ? d : v }
let fm = FileManager.default, home = NSHomeDirectory(), kit = Bundle.main.resourceURL!.appendingPathComponent("kit").path
// No space in this path: some of the engine's own tools cannot live in "Application Support".
let dir = env("BC_DIR", home + "/Library/BackroomCrew"), port = env("KIT_PORT", "8841"), base = "http://127.0.0.1:\(port)/", work = env("KIT_WORK", home + "/Backroom Crew"), fresh = env("BC_FRESH", "") != ""
func read(_ p: String) -> String { ((try? String(contentsOfFile: p, encoding: .utf8)) ?? "").trimmingCharacters(in: .whitespacesAndNewlines) }
func log(_ s: String) {
  let p = dir + "/install-log.txt"; try? fm.createDirectory(atPath: dir, withIntermediateDirectories: true); if !fm.fileExists(atPath: p) { fm.createFile(atPath: p, contents: nil) }
  if let h = FileHandle(forWritingAtPath: p) { h.seekToEndOfFile(); h.write((s + "\n").data(using: .utf8)!); h.closeFile() }
}
// Runs on the main thread from the run loop, not from the main queue: while the app waits for the desk to stop, a block of the main queue could wait for itself for ever.
func later(_ f: @escaping () -> Void) { RunLoop.main.perform(inModes: [.default, .common, .modalPanel, .eventTracking], block: f); CFRunLoopWakeUp(CFRunLoopGetMain()) }
struct Note: Error { let text: String }

// Every text comes from lang/*.json, the same files the web pages use; lang/mac/words.json holds what is different on a Mac.
enum Words {
  static let order = ["en", "zh", "zh-TW", "ja", "ko", "es", "fr", "de", "pt"]
  static func json(_ p: String) -> [String: Any] { (try? JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: p)))) as? [String: Any] ?? [:] }
  static let all: [String: [String: Any]] = { let m = json(kit + "/lang/mac/words.json"); var o: [String: [String: Any]] = [:]
    for l in order { o[l] = json(kit + "/lang/\(l).json").merging(m[l] as? [String: Any] ?? [:]) { $1 } }; return o }()
  static var code = pick()
  static func pick() -> String {
    if let l = json(dir + "/home/kit.json")["lang"] as? String, order.contains(l) { return l }
    let n = Locale.preferredLanguages.first ?? "en"; if n.range(of: "^zh-(TW|HK|MO|Hant)", options: .regularExpression) != nil { return "zh-TW" }
    let s = String(n.split(separator: "-")[0]); return order.contains(s) ? s : "en" }
}
func w(_ k: String, _ a: Any...) -> String {
  var s = Words.all[Words.code]?[k] as? String ?? Words.all["en"]?[k] as? String ?? k; for (i, x) in a.enumerated() { s = s.replacingOccurrences(of: "{\(i)}", with: "\(x)") }; return s }

// --- the engine and the desk
func python() -> String? {
  for r in [dir + "/engine", fresh ? "" : home + "/.hermes"] where !r.isEmpty {
    var got: [(Date, String)] = []; let i = r + "/installs"
    for a in (try? fm.contentsOfDirectory(atPath: i)) ?? [] { for e in (try? fm.contentsOfDirectory(atPath: "\(i)/\(a)/environments")) ?? [] {
      let p = "\(i)/\(a)/environments/\(e)/venv/bin/python"; if fm.isExecutableFile(atPath: p) { got.append(((try? fm.attributesOfItem(atPath: p)[.modificationDate] as? Date) ?? .distantPast, p)) } } }
    if let f = got.max(by: { $0.0 < $1.0 }) { return f.1 } }
  return nil }
// The engine counts as installed only after the last step ended well, or when the person already had Hermes.
func installed() -> Bool { fm.fileExists(atPath: dir + "/panel.py") && python() != nil && (fm.fileExists(atPath: dir + "/engine-ready.txt") || !fm.fileExists(atPath: dir + "/engine")) }
func stamp() -> String { read(kit + "/stamp.txt") }
func same() -> Bool { !stamp().isEmpty && read(dir + "/version.txt") == stamp() }
let net: URLSession = { let c = URLSessionConfiguration.ephemeral; c.connectionProxyDictionary = [:]; return URLSession(configuration: c) }()
func ask(_ path: String, post: Bool = false, wait: Double = 1.5) -> Bool {
  var q = URLRequest(url: URL(string: base + path)!, timeoutInterval: wait); if post { q.httpMethod = "POST"; q.setValue("1", forHTTPHeaderField: "X-Kit") }
  var ok = false; let s = DispatchSemaphore(value: 0); net.dataTask(with: q) { _, r, _ in ok = (r as? HTTPURLResponse)?.statusCode == 200; s.signal() }.resume(); _ = s.wait(timeout: .now() + wait + 1); return ok }
func killTree(_ p: Process?) {
  guard let p = p, p.isRunning else { return }
  let q = Process(), o = Pipe(); q.executableURL = URL(fileURLWithPath: "/bin/ps"); q.arguments = ["-axo", "pid=,ppid="]; q.standardOutput = o; try? q.run()
  let t = String(data: o.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""; var kids: [Int32: [Int32]] = [:]
  for l in t.split(separator: "\n") { let a = l.split(separator: " ").compactMap { Int32($0) }; if a.count == 2 { kids[a[1], default: []].append(a[0]) } }
  var all = [p.processIdentifier], i = 0; while i < all.count { all += kids[all[i]] ?? []; i += 1 }
  for x in all.reversed() { kill(x, SIGTERM) } }

// --- the app window: the pages come from the desk on this computer
final class Desk: NSObject, NSWindowDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandler {
  let win: NSWindow, web: WKWebView; let note: (String?, String?) -> Void; var tries = 0
  init(note: @escaping (String?, String?) -> Void) {
    self.note = note; let c = WKWebViewConfiguration(), u = WKUserContentController(); c.userContentController = u
    u.addUserScript(WKUserScript(source: "window.chrome=window.chrome||{};window.chrome.webview={mac:true,postMessage:m=>webkit.messageHandlers.kit.postMessage(String(m))};", injectionTime: .atDocumentStart, forMainFrameOnly: true))
    let a = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1280, height: 800), z = NSSize(width: min(1440, a.width * 0.92), height: min(920, a.height * 0.92))
    win = NSWindow(contentRect: NSRect(x: a.midX - z.width / 2, y: a.midY - z.height / 2, width: z.width, height: z.height), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
    web = WKWebView(frame: .zero, configuration: c); super.init()
    win.titlebarAppearsTransparent = true; win.titleVisibility = .hidden; win.isReleasedWhenClosed = false; win.minSize = NSSize(width: 420, height: 520); win.backgroundColor = NSColor(red: 0.04, green: 0.094, blue: 0.114, alpha: 1); win.appearance = NSAppearance(named: .darkAqua); win.title = "Backroom Crew"
    win.contentView = web; win.delegate = self; win.setFrameAutosaveName("desk-\(port)"); web.uiDelegate = self; web.navigationDelegate = self; u.add(self, name: "kit"); if #available(macOS 12.0, *) { web.underPageBackgroundColor = win.backgroundColor } }
  func go(_ page: String) { web.load(URLRequest(url: URL(string: base + page)!)) }
  func front() { NSApp.setActivationPolicy(.regular); if win.isMiniaturized { win.deminiaturize(nil) }; win.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) }
  func windowShouldClose(_ s: NSWindow) -> Bool { s.orderOut(nil); note(nil, nil); return false }
  func ours(_ u: URL?) -> Bool { u?.absoluteString.hasPrefix(base) ?? false }
  static func outside(_ u: URL?) { if let u = u, u.scheme == "https" || u.scheme == "http" { NSWorkspace.shared.open(u) } }
  // Only kinds of file that are read, never run, open directly. Everything else is shown in its folder.
  static let safe: Set<String> = ["txt", "md", "csv", "pdf", "docx", "xlsx", "pptx", "png", "jpg", "jpeg", "webp", "gif", "json", "html", "htm"]
  func openFile(_ u: URL) {
    let root = URL(fileURLWithPath: work).standardizedFileURL.path, f = URL(fileURLWithPath: work + "/" + String(u.path.dropFirst(6))).standardizedFileURL
    guard f.path.hasPrefix(root + "/"), fm.fileExists(atPath: f.path) else { Desk.outside(u); return }
    if Desk.safe.contains(f.pathExtension.lowercased()), NSWorkspace.shared.open(f) { return }; NSWorkspace.shared.activateFileViewerSelecting([f]) }
  func webView(_ v: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
    if let u = a.request.url { if ours(u), u.path.hasPrefix("/file/") { openFile(u) } else { Desk.outside(u) } }; return nil }
  func webView(_ v: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler h: @escaping (WKNavigationActionPolicy) -> Void) {
    guard a.targetFrame?.isMainFrame ?? false else { h(.allow); return }
    if ours(a.request.url) || a.request.url?.scheme == "about" { h(.allow) } else { h(.cancel); Desk.outside(a.request.url) } }
  func webView(_ v: WKWebView, didFinish n: WKNavigation!) { tries = 0 }
  func webView(_ v: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { if tries < 5, (e as NSError).code != NSURLErrorCancelled { tries += 1; DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.go("") } } }
  func webViewWebContentProcessDidTerminate(_ v: WKWebView) { v.reload() }
  func webView(_ v: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping () -> Void) { let a = NSAlert(); a.messageText = w("app"); a.informativeText = m; a.beginSheetModal(for: win) { _ in h() } }
  func webView(_ v: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping (Bool) -> Void) { let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: w("w_close")); a.beginSheetModal(for: win) { h($0 == .alertFirstButtonReturn) } }
  func webView(_ v: WKWebView, runJavaScriptTextInputPanelWithPrompt p: String, defaultText d: String?, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping (String?) -> Void) {
    let a = NSAlert(), t = NSTextField(frame: NSRect(x: 0, y: 0, width: 280, height: 24)); t.stringValue = d ?? ""; a.messageText = p; a.accessoryView = t; a.addButton(withTitle: "OK"); a.addButton(withTitle: w("w_close")); a.beginSheetModal(for: win) { h($0 == .alertFirstButtonReturn ? t.stringValue : nil) } }
  func webView(_ v: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler h: @escaping ([URL]?) -> Void) {
    let o = NSOpenPanel(); o.allowsMultipleSelection = p.allowsMultipleSelection; o.canChooseDirectories = p.allowsDirectories; o.beginSheetModal(for: win) { h($0 == .OK ? o.urls : nil) } }
  @available(macOS 12.0, *) func webView(_ v: WKWebView, requestMediaCapturePermissionFor o: WKSecurityOrigin, initiatedByFrame f: WKFrameInfo, type: WKMediaCaptureType, decisionHandler h: @escaping (WKPermissionDecision) -> Void) { h(o.host == "127.0.0.1" && type == .microphone ? .grant : .deny) }
  func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
    guard ours(m.frameInfo.request.url), let t = m.body as? String else { return }
    if t == "drag", let e = NSApp.currentEvent { win.performDrag(with: e) }; if t == "max" { win.zoom(nil) }; if t == "min" { win.miniaturize(nil) }; if t == "close" { win.performClose(nil) }
    if t.hasPrefix("note\n") { let p = t.components(separatedBy: "\n"); if p.count > 2, !(win.isVisible && win.isKeyWindow) { note(p[1], p[2...].joined(separator: " ")) } } }
}

// --- the first window: install, wait, try again
final class App: NSObject, NSApplicationDelegate {
  let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 840, height: 424), styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
  let head = NSTextField(labelWithString: ""), text = NSTextField(wrappingLabelWithString: ""), bar = NSProgressIndicator(), main = NSButton(title: "", target: nil, action: nil), lang = NSPopUpButton()
  var state = "hello", why = "", step = 0, began = Date(), panel: Process?, stage: Process?, closing = false, desk: Desk?, tray: NSStatusItem?, told = false, old: Int32 = 0
  static let steps = ["prerequisites", "repository", "venv", "python-deps"]   // the official installer's own steps; "products" is left out on purpose: it changes the user's PATH

  func applicationDidFinishLaunching(_ n: Notification) {
    // A second copy: the one that is open comes to the front, or makes room for a newer one.
    if let b = Bundle.main.bundleIdentifier, !fresh, let o = NSRunningApplication.runningApplications(withBundleIdentifier: b).first(where: { $0 != .current }) {
      let a = NSAlert(); a.messageText = w("app"); a.informativeText = w("i_newer"); a.addButton(withTitle: "OK"); a.addButton(withTitle: w("w_close")); NSApp.activate(ignoringOtherApps: true)
      if same() || a.runModal() != .alertFirstButtonReturn { o.activate(options: [.activateIgnoringOtherApps]); exit(0) }
      o.terminate(); let end = Date() + 40; while !o.isTerminated && Date() < end { RunLoop.current.run(until: Date() + 0.2) }
      if !o.isTerminated { let x = NSAlert(); x.messageText = w("app"); x.informativeText = w("i_other"); x.runModal(); exit(0) } }
    menu(); build(); draw(); win.center(); win.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
    Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in self.tick() }
    if installed() && same() || env("BC_AUTO", "") != "" { go() } }
  func menu() {   // without an Edit menu, copy and paste do not work in the window
    let m = NSMenu(), a = NSMenuItem(), e = NSMenuItem(), v = NSMenuItem(), am = NSMenu(), em = NSMenu(title: "Edit"), vm = NSMenu(title: "Window"); m.addItem(a); m.addItem(e); m.addItem(v); a.submenu = am; e.submenu = em; v.submenu = vm
    am.addItem(withTitle: w("i_show"), action: #selector(show), keyEquivalent: "0"); am.addItem(withTitle: "Hide", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h"); am.addItem(.separator()); am.addItem(withTitle: w("i_quit_b"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
    em.addItem(withTitle: "Undo", action: Selector(("undo:")), keyEquivalent: "z"); em.addItem(withTitle: "Redo", action: Selector(("redo:")), keyEquivalent: "Z"); em.addItem(.separator())
    em.addItem(withTitle: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x"); em.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c"); em.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v"); em.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
    vm.addItem(withTitle: "Minimize", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m"); vm.addItem(withTitle: "Close", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w"); NSApp.mainMenu = m }
  func build() {
    let v = win.contentView!; win.backgroundColor = NSColor(red: 0.05, green: 0.125, blue: 0.153, alpha: 1); win.appearance = NSAppearance(named: .darkAqua); win.titlebarAppearsTransparent = true; win.isReleasedWhenClosed = false
    let pic = NSImageView(frame: NSRect(x: 10, y: 62, width: 212, height: 212)); pic.image = NSImage(contentsOfFile: kit + "/lead.png"); pic.imageScaling = .scaleProportionallyUpOrDown
    head.frame = NSRect(x: 234, y: 318, width: 572, height: 44); head.font = .systemFont(ofSize: 28, weight: .bold); head.textColor = NSColor(red: 0.91, green: 0.95, blue: 0.945, alpha: 1); text.frame = NSRect(x: 236, y: 134, width: 570, height: 176); text.font = .systemFont(ofSize: 15); text.textColor = head.textColor; text.isSelectable = true
    bar.frame = NSRect(x: 234, y: 110, width: 572, height: 14); bar.style = .bar; bar.isIndeterminate = true
    main.frame = NSRect(x: 234, y: 40, width: 572, height: 56); main.isBordered = false; main.wantsLayer = true; main.layer?.backgroundColor = NSColor(red: 1, green: 0.824, blue: 0.247, alpha: 1).cgColor; main.layer?.cornerRadius = 10; main.target = self; main.action = #selector(go); main.keyEquivalent = "\r"
    lang.frame = NSRect(x: 650, y: 372, width: 160, height: 28); lang.addItems(withTitles: Words.order.map { Words.all[$0]?["_name"] as? String ?? $0 }); lang.selectItem(at: Words.order.firstIndex(of: Words.code) ?? 0); lang.target = self; lang.action = #selector(speak); lang.setAccessibilityLabel("Language")
    for x in [pic, head, text, bar, main, lang] as [NSView] { v.addSubview(x) } }
  @objc func speak() { Words.code = Words.order[lang.indexOfSelectedItem]; menu(); draw() }
  func set(_ s: String) { DispatchQueue.main.async { if self.closing { return }; self.state = s; self.draw() } }
  func tick() {
    if state == "install" { draw() }
    if state == "run", let p = panel, !p.isRunning { why = w("i_stopped"); desk?.win.orderOut(nil); win.makeKeyAndOrderFront(nil); set("bad") } }
  func draw() {
    let busy = state == "install" || state == "start"; bar.isHidden = !busy; if busy { bar.startAnimation(nil) } else { bar.stopAnimation(nil) }; main.isEnabled = !busy; win.title = w("app"); var b = w("i_wait")
    switch state {
    case "hello": head.stringValue = w("i_install"); text.stringValue = w("i_install_t"); b = w("i_install_b")
    case "install": head.stringValue = w("i_busy"); text.stringValue = w("i_step", step + 1, w("i_s\(step + 1)"), Int(Date().timeIntervalSince(began) / 60)) + (step == 0 ? "\n\n" + w("i_git") : "")
    case "start": head.stringValue = w("i_start"); text.stringValue = w("i_start_t")
    case "run": head.stringValue = w("i_run"); text.stringValue = w("i_tray"); b = w("i_run_b")
    default: head.stringValue = w("i_bad"); text.stringValue = why + "\n\n" + w("i_bad_t"); b = w("i_bad_b") }
    main.attributedTitle = NSAttributedString(string: b, attributes: [.font: NSFont.systemFont(ofSize: 18, weight: .bold), .foregroundColor: NSColor(red: 0.17, green: 0.133, blue: 0, alpha: 1)]) }
  @objc func go() {
    if state == "run" { open(""); return }; if state == "install" || state == "start" { return }
    began = Date(); step = 0; state = installed() ? "start" : "install"; draw(); Thread.detachNewThread { self.job() } }
  func job() {
    do {
      if !installed() || !same() { try unpack(); if python() == nil || fm.fileExists(atPath: dir + "/engine") && !fm.fileExists(atPath: dir + "/engine-ready.txt") { try engine() }; try stamp().write(toFile: dir + "/version.txt", atomically: true, encoding: .utf8) }
      if closing { return }; set("start"); try start(); set("run"); DispatchQueue.main.async { self.open("") } }
    catch { if closing { return }; log("\(error)"); why = (error as? Note)?.text ?? w("i_error") + " " + error.localizedDescription; set("bad") } }
  func unpack() throws {
    try fm.createDirectory(atPath: dir, withIntermediateDirectories: true)
    for case let f as String in fm.enumerator(atPath: kit)! { let a = kit + "/" + f, b = dir + "/" + f; var d: ObjCBool = false; fm.fileExists(atPath: a, isDirectory: &d)
      if d.boolValue { try fm.createDirectory(atPath: b, withIntermediateDirectories: true) } else { try Data(contentsOf: URL(fileURLWithPath: a)).write(to: URL(fileURLWithPath: b), options: .atomic) } } }
  func engine() throws {
    let free = (try? fm.attributesOfFileSystem(forPath: dir)[.systemFreeSize] as? NSNumber)?.int64Value ?? 0; if free < 6 << 30 { throw Note(text: w("i_space")) }
    let pin = read(dir + "/installer/commit.txt")
    for (i, s) in App.steps.enumerated() {
      step = i; log("\n== \(s) \(Date())"); let p = Process(), o = Pipe(); p.executableURL = URL(fileURLWithPath: "/bin/bash"); p.arguments = [dir + "/installer/install.sh", "--stage", s, "--commit", pin, "--non-interactive", "--skip-browser", "--skip-computer-use", "--json"]
      p.currentDirectoryURL = URL(fileURLWithPath: dir); p.environment = around(["HERMES_HOME": dir + "/engine"]); p.standardOutput = o; p.standardError = o; p.standardInput = FileHandle.nullDevice; stage = p; try p.run(); if closing { killTree(p); return }
      var tail = ""; while true { let d = o.fileHandleForReading.availableData; if d.isEmpty { break }; let t = String(decoding: d, as: UTF8.self); log(t); tail = String((tail + t).suffix(6000)) }
      p.waitUntilExit(); if closing { return }
      if p.terminationStatus != 0 { let t = tail.lowercased(); throw Note(text: ["could not resolve", "timed out", "timeout", "failed to connect", "network", "ssl", "tls"].contains { t.contains($0) } ? w("i_net") : w("i_failed") + "\n" + dir + "/install-log.txt") } }
    if python() == nil { throw Note(text: w("i_lost")) }; try "\(Date())".write(toFile: dir + "/engine-ready.txt", atomically: true, encoding: .utf8) }
  // An app started from the Finder gets a very short PATH; Homebrew's folders are where people keep git and other tools.
  func around(_ more: [String: String]) -> [String: String] { var e = ProcessInfo.processInfo.environment; e["PATH"] = (e["PATH"] ?? "/usr/bin:/bin:/usr/sbin:/sbin") + ":/opt/homebrew/bin:/usr/local/bin"; e["LC_ALL"] = nil; e["LANG"] = "en_US.UTF-8"; return e.merging(more) { $1 } }
  func start() throws {
    try fm.createDirectory(atPath: work, withIntermediateDirectories: true); try fm.createDirectory(atPath: dir + "/home", withIntermediateDirectories: true); if ask("words") { throw Note(text: w("i_other")) }
    let p = Process(); p.executableURL = URL(fileURLWithPath: python()!); p.arguments = ["-X", "utf8", dir + "/panel.py"]; p.currentDirectoryURL = URL(fileURLWithPath: dir); p.standardInput = FileHandle.nullDevice
    fm.createFile(atPath: dir + "/desk-log.txt", contents: nil); if let l = FileHandle(forWritingAtPath: dir + "/desk-log.txt") { p.standardOutput = l; p.standardError = l }
    p.environment = around(["KIT_WORK": work, "KIT_LANG": Words.code, "KIT_PORT": port, "KIT_PARENT": "\(ProcessInfo.processInfo.processIdentifier)", "KIT_EARS_CLI": Bundle.main.bundlePath + "/Contents/Helpers/whisper-cli"]); try p.run(); panel = p
    for _ in 0..<120 { if closing || ask("words") { return }; if !p.isRunning { break }; Thread.sleep(forTimeInterval: 0.7) }
    throw Note(text: w("i_nostart")) }
  func open(_ page: String) {
    if closing { return }; if desk == nil { desk = Desk(note: say) }; bars(); let d = desk!; if page != "" || old != panel?.processIdentifier { old = panel?.processIdentifier ?? 0; d.go(page) }; win.orderOut(nil); d.front() }
  @objc func show() { if state == "run" { open("") } else { win.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) } }
  func bars() {
    let l = Words.pick(); if l != Words.code { Words.code = l; menu() }
    if tray == nil { tray = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength); let i = NSImage(contentsOfFile: kit + "/art/icon.png"); i?.size = NSSize(width: 18, height: 18); tray!.button?.image = i }
    let m = NSMenu(); m.addItem(withTitle: w("i_show"), action: #selector(show), keyEquivalent: "").target = self; m.addItem(withTitle: w("i_quit_b"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: ""); tray!.menu = m }
  func say(_ t: String?, _ b: String?) {
    bars(); if t == nil { if told { return }; told = true }; let c = UNMutableNotificationContent(); c.title = t ?? w("app"); c.body = t == nil ? w("i_tray") : b ?? ""; let n = UNUserNotificationCenter.current()
    n.requestAuthorization(options: [.alert, .sound]) { ok, _ in if ok { n.add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil)) } } }
  func applicationShouldHandleReopen(_ a: NSApplication, hasVisibleWindows: Bool) -> Bool { show(); return true }
  func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { state != "run" && desk == nil }
  func applicationShouldTerminate(_ a: NSApplication) -> NSApplication.TerminateReply {
    if state == "install" && !fresh { let q = NSAlert(); q.messageText = w("app"); q.informativeText = w("i_quit"); q.addButton(withTitle: w("w_close")); q.addButton(withTitle: w("i_wait")); if q.runModal() != .alertFirstButtonReturn { win.makeKeyAndOrderFront(nil); return .terminateCancel } }
    closing = true; desk?.win.orderOut(nil); win.orderOut(nil); let p = panel, s = stage
    DispatchQueue.global().async { killTree(s); if let p = p, p.isRunning { _ = ask("quit", post: true, wait: 3); let end = Date() + 25; while p.isRunning && Date() < end { Thread.sleep(forTimeInterval: 0.2) }; killTree(p) }
      later { NSApp.reply(toApplicationShouldTerminate: true) } }
    return .terminateLater }
}
// "kill" from a terminal ends the app like Quit does
signal(SIGTERM, SIG_IGN); let term = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main); term.setEventHandler { later { NSApp.terminate(nil) } }; term.resume()
let app = NSApplication.shared, me = App(); app.delegate = me; app.setActivationPolicy(.regular); app.run()
