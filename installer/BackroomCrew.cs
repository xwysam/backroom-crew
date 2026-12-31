// Backroom Crew: one window that installs everything for this user only, then starts and stops the desk.
using System; using System.Collections.Generic; using System.Diagnostics; using System.Drawing; using System.Globalization; using System.IO; using System.IO.Compression;
using System.Linq; using System.Net; using System.Reflection; using System.Runtime.CompilerServices; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Web.Script.Serialization; using System.Windows.Forms;
[assembly: AssemblyTitle("Backroom Crew")] [assembly: AssemblyVersion("0.8.1.0")]
class App : Form {
  static string Env(string k, string d) { var v = Environment.GetEnvironmentVariable(k); return string.IsNullOrEmpty(v) ? d : v; }
  static readonly string Local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
  static readonly bool Parts = Resolve();   // first: the window component is loaded from our own folder
  static readonly string Dir = Env("BC_DIR", Path.Combine(Local, "BackroomCrew")), Port = Env("KIT_PORT", "8841"), Url = "http://127.0.0.1:" + Port + "/";
  static readonly string Work = Env("KIT_WORK", Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Backroom Crew"));
  // Every text comes from lang/*.json inside this file, the same files the web pages use.
  static readonly string[] Order = { "en", "zh", "zh-TW", "ja", "ko", "es", "fr", "de", "pt" };
  static readonly Dictionary<string, Dictionary<string, object>> Lang = Read(); static string Code = Pick();
  static Dictionary<string, Dictionary<string, object>> Read() {
    var o = new Dictionary<string, Dictionary<string, object>>(); using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("kit")) using (var z = new ZipArchive(s))
      foreach (var e in z.Entries.Where(x => Regex.IsMatch(x.FullName, @"^lang/[^/]+\.json$")).OrderBy(x => { var i = Array.IndexOf(Order, Path.GetFileNameWithoutExtension(x.Name)); return i < 0 ? 99 : i; }))
        using (var r = new StreamReader(e.Open(), Encoding.UTF8)) o[Path.GetFileNameWithoutExtension(e.Name)] = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(r.ReadToEnd());
    return o; }
  static string Pick() {
    try { var k = Path.Combine(Dir, "home", "kit.json"); if (File.Exists(k)) { var m = Regex.Match(File.ReadAllText(k), "\"lang\":\\s*\"([^\"]+)\""); if (m.Success && Lang.ContainsKey(m.Groups[1].Value)) return m.Groups[1].Value; } } catch (IOException) { }
    var n = CultureInfo.CurrentUICulture.Name; if (Regex.IsMatch(n, "^zh-(TW|HK|MO|Hant)", RegexOptions.IgnoreCase)) return "zh-TW"; n = n.Split('-')[0]; return Lang.ContainsKey(n) ? n : "en"; }
  static bool Resolve() { AppDomain.CurrentDomain.AssemblyResolve += (o, e) => { var n = new AssemblyName(e.Name).Name; var f = Path.Combine(Dir, "app", n + ".dll"); return n.StartsWith("Microsoft.Web.WebView2.") && File.Exists(f) ? Assembly.LoadFrom(f) : null; }; return true; }
  static string W(string key, params object[] a) { object v; if (!Lang[Code].TryGetValue(key, out v)) v = Lang["en"][key]; return a.Length == 0 ? (string)v : string.Format((string)v, a); }
  // The official installer's own steps. "products" is left out on purpose: it changes the user's PATH, which the desk does not need.
  static readonly string[] Steps = { "prerequisites", "repository", "venv", "python-deps" };
  readonly Label head = new Label(), text = new Label(); readonly ProgressBar bar = new ProgressBar(); readonly Button main = new Button(), files = new Button(), link = new Button(); readonly ComboBox lang = new ComboBox();
  internal static bool Auto, Back; string state = "hello", why = ""; int step = 0; DateTime began; Process panel, stage; bool closing; readonly System.Windows.Forms.Timer clock = new System.Windows.Forms.Timer();

  App() {
    Font = new Font("Microsoft YaHei UI", 11f); BackColor = Color.FromArgb(13, 32, 39); ForeColor = Color.FromArgb(232, 242, 241); AutoScaleMode = AutoScaleMode.Dpi; AutoScaleDimensions = new SizeF(96, 96);
    ClientSize = new Size(840, 424); FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
    head.SetBounds(232, 52, 580, 50); text.SetBounds(234, 108, 572, 176); bar.SetBounds(234, 292, 572, 14); var pic = new PictureBox { SizeMode = PictureBoxSizeMode.Zoom, Bounds = new Rectangle(10, 150, 212, 212) }; using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("lead")) pic.Image = new Bitmap(s); Controls.Add(pic);
    main.SetBounds(234, 316, 572, 60); Paint(main, Color.FromArgb(255, 210, 63), Color.FromArgb(43, 34, 0)); main.Click += delegate { Go(); };
    files.SetBounds(234, 384, 280, 32); link.SetBounds(526, 384, 280, 32); lang.SetBounds(656, 16, 150, 30); lang.DropDownStyle = ComboBoxStyle.DropDownList; lang.AccessibleName = "Language"; foreach (var l in Lang.Values) lang.Items.Add(l["_name"]); lang.SelectedIndex = Lang.Keys.ToList().IndexOf(Code);
    foreach (var b in new[] { files, link }) Paint(b, Color.FromArgb(27, 62, 73), ForeColor);
    files.Click += delegate { Directory.CreateDirectory(Work); Process.Start("explorer.exe", "\"" + Work + "\""); }; link.Click += delegate { Open("setup#ai"); }; HandleCreated += delegate { try { int on = 1; DwmSetWindowAttribute(Handle, 20, ref on, 4); } catch { } }; lang.SelectedIndexChanged += delegate { Code = Lang.Keys.ElementAt(lang.SelectedIndex); Draw(); };
    Controls.AddRange(new Control[] { main, files, link, lang, head, text, bar }); AcceptButton = main; clock.Interval = 1000; clock.Tick += delegate { Tick(); }; clock.Start();
    Shown += delegate { if (Installed() && (Same() || Auto)) Go(); }; FormClosing += Bye; Draw();
  }
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  static new void Paint(Button b, Color back, Color fore) { b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.BackColor = back; b.ForeColor = fore; }
  static string Python() {
    foreach (var r in new[] { Path.Combine(Dir, "engine"), Env("BC_FRESH", "") == "" ? Path.Combine(Local, "hermes") : "" }) {
      var i = Path.Combine(r, "installs"); if (r == "" || !Directory.Exists(i)) continue;
      var f = Directory.GetDirectories(i).Select(x => Path.Combine(x, "environments")).Where(Directory.Exists).SelectMany(Directory.GetDirectories).Select(x => Path.Combine(x, "venv", "Scripts", "python.exe")).Where(File.Exists).OrderBy(File.GetLastWriteTimeUtc).LastOrDefault();
      if (f != null) return f; }
    return null; }
  // The engine counts as installed only after the last step ended well, or when the person already had Hermes.
  static bool Installed() { return File.Exists(Path.Combine(Dir, "panel.py")) && Python() != null && (File.Exists(Path.Combine(Dir, "engine-ready.txt")) || !Directory.Exists(Path.Combine(Dir, "engine"))); }
  static string Stamp() { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("stamp")) using (var r = new StreamReader(s)) return r.ReadToEnd().Trim(); }
  static bool Same() { var f = Path.Combine(Dir, "version.txt"); return File.Exists(f) && File.ReadAllText(f).Trim() == Stamp(); }
  static bool Alive() { try { var q = (HttpWebRequest)WebRequest.Create(Url + "words"); q.Timeout = 1500; q.Proxy = null; using (var r = q.GetResponse()) return true; } catch { return false; } }
  // The desk opens in a window of its own. A computer without WebView2 gets it in the browser, as before.
  Form desk, rail; NotifyIcon tray; bool told, loader; string old = "";
  void Open(string page) { if (InvokeRequired) { BeginInvoke((Action)(() => Open(page))); return; } if (closing) return; if (Env("BC_BROWSER", "") != "") { Browse(page); return; } try { Window(page); } catch (Exception e) { Plain(page, e); } }
  void Plain(string page, Exception e) { try { File.AppendAllText(Path.Combine(Dir, "install-log.txt"), "\nwindow: " + e.GetType().Name + " " + e.Message + "\n"); } catch { } if (desk != null) desk.Hide(); Show(); Browse(page); }
  [MethodImpl(MethodImplOptions.NoInlining)] async void Window(string page) {
    try {
      if (desk == null || desk.IsDisposed) { if (!loader) Microsoft.Web.WebView2.Core.CoreWebView2Environment.SetLoaderDllFolderPath(Path.Combine(Dir, "app", Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE") == "ARM64" ? "arm64" : "x64")); loader = true; desk = new Desk(Url, Dir, Work, Say); desk.VisibleChanged += delegate { Tray(); }; if (rail == null) rail = new Rail(Url); }
      var d = (Desk)desk; var go = d.Visible || page != "" || old == "" || panel == null || old != panel.Id.ToString(); d.Front(); Hide(); Tray(); if (go) { old = panel == null ? "" : panel.Id.ToString(); await d.Go(page); } }
    catch (Exception e) { Plain(page, e); } }
  void Tray() {
    if (tray == null) { tray = new NotifyIcon { Icon = Icon }; var m = new ContextMenuStrip(); m.Items.Add("", null, delegate { Open(""); }); m.Items.Add("", null, delegate { Quit(); }); tray.ContextMenuStrip = m; tray.MouseClick += (o, e) => { if (e.Button == MouseButtons.Left) Open(""); }; tray.BalloonTipClicked += delegate { Open(""); }; }
    try { Pick_(); } catch { } tray.Text = W("app"); tray.ContextMenuStrip.Items[0].Text = W("i_show"); tray.ContextMenuStrip.Items[1].Text = W("i_quit_b"); tray.Visible = true; }
  void Pick_() { var c = Pick(); if (Lang.ContainsKey(c)) Code = c; }
  void Say(string title, string body) { Tray(); if (title == null) { if (told) return; told = true; title = W("app"); body = W("i_tray"); } tray.ShowBalloonTip(6000, title, string.IsNullOrEmpty(body) ? " " : body, ToolTipIcon.None); }
  void Quit() { if (desk != null) { desk.Hide(); ((Desk)desk).Leaving = true; } Close(); }
  void Browse(string page) { try { Process.Start(Url + page); } catch { MessageBox.Show(W("i_browser") + " " + Url + page, "Backroom Crew"); } }
  void Set(string s) { if (closing) return; if (InvokeRequired) { try { BeginInvoke((Action)(() => Set(s))); } catch (InvalidOperationException) { } return; } state = s; Draw(); }
  void Tick() {
    if (state == "install" || state == "start") Draw();
    if (state == "run" && panel != null && panel.HasExited) { why = W("i_stopped"); if (desk != null) { desk.Hide(); Show(); Activate(); } Set("bad"); } }
  void Draw() {
    var face = Code == "ja" ? "Yu Gothic UI" : Code == "ko" ? "Malgun Gothic" : Code == "zh-TW" ? "Microsoft JhengHei UI" : "Microsoft YaHei UI";
    if (text.Font.Name != face || head.Font.Size < 20) { text.Font = files.Font = link.Font = new Font(face, 11f); head.Font = new Font(face, 21f, FontStyle.Bold); main.Font = new Font(face, 14f, FontStyle.Bold); }
    Text = W("app"); files.Text = W("i_files"); link.Text = W("i_ai"); files.Visible = link.Visible = state == "run"; bar.Visible = state == "install" || state == "start"; main.Enabled = !bar.Visible; if (bar.Visible) bar.Style = ProgressBarStyle.Marquee;
    if (state == "hello") { head.Text = W("i_install"); main.Text = W("i_install_b"); text.Text = W("i_install_t"); }
    if (state == "install") { head.Text = W("i_busy"); main.Text = W("i_wait"); text.Text = W("i_step", step + 1, W("i_s" + (step + 1)), (int)(DateTime.Now - began).TotalMinutes); }
    if (state == "start") { head.Text = W("i_start"); main.Text = W("i_wait"); text.Text = W("i_start_t"); }
    if (state == "run") { head.Text = W("i_run"); main.Text = W("i_run_b"); text.Text = W("i_run_t"); }
    if (state == "bad") { head.Text = W("i_bad"); main.Text = W("i_bad_b"); text.Text = why + "\n\n" + W("i_bad_t"); }
    if (main.Enabled && !main.Focused && !lang.Focused) main.Focus(); }
  void Go() {
    if (state == "run") { Open(""); return; } if (state == "install" || state == "start") return;
    began = DateTime.Now; step = 0; state = Installed() ? "start" : "install"; Draw(); new Thread(Work_) { IsBackground = true }.Start(); }
  void Work_() {
    try {
      if (!Installed() || !Same()) { Unpack(); if (Python() == null || Directory.Exists(Path.Combine(Dir, "engine")) && !File.Exists(Path.Combine(Dir, "engine-ready.txt"))) Engine(); Shortcuts(); File.WriteAllText(Path.Combine(Dir, "version.txt"), Stamp()); }
      if (closing) return; Set("start"); Start(); Set("run"); Open(""); }
    catch (Exception e) { if (closing) return; try { File.AppendAllText(Path.Combine(Dir, "install-log.txt"), "\n" + e + "\n"); } catch { } if (Return()) return; why = e is Note ? e.Message : W("i_error") + " " + e.Message; Set("bad"); } }
  // An update that does not start gives way to the version before, once.
  bool Return() {
    var f = Path.Combine(Dir, "update", "previous.exe"); if (!Auto || Back || !File.Exists(f)) return false;
    try { Stop(panel); panel = null; File.WriteAllText(Path.Combine(Dir, "update", "failed.txt"), Stamp()); Process.Start(new ProcessStartInfo(f, "--update --back") { UseShellExecute = false }); BeginInvoke((Action)Quit); return true; } catch { return false; } }
  static void Put(string from, string to) { for (int i = 0; ; i++) try { File.Copy(from, to, true); return; } catch (IOException) { if (i > 40) throw; Thread.Sleep(250); } }   // the version before may need a moment to let go of its file
  class Note : Exception { public Note(string m) : base(m) { } }
  void Unpack() {
    Directory.CreateDirectory(Dir); var root = Path.GetFullPath(Dir) + Path.DirectorySeparatorChar;
    using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("kit")) using (var z = new ZipArchive(s)) foreach (var e in z.Entries) {
      var to = Path.GetFullPath(Path.Combine(Dir, e.FullName)); if (e.Name == "" || !to.StartsWith(root)) continue; Directory.CreateDirectory(Path.GetDirectoryName(to)); e.ExtractToFile(to, true); }
    var me = Path.Combine(Dir, "BackroomCrew.exe"); if (!string.Equals(Application.ExecutablePath, me, StringComparison.OrdinalIgnoreCase)) Put(Application.ExecutablePath, me); }
  void Engine() {
    var free = new DriveInfo(Path.GetPathRoot(Path.GetFullPath(Dir))).AvailableFreeSpace; if (free < 6L << 30) throw new Note(W("i_space"));
    var log = Path.Combine(Dir, "install-log.txt"); var pin = File.ReadAllText(Path.Combine(Dir, "installer", "commit.txt")).Trim();
    for (int i = 0; i < Steps.Length; i++) { step = i; var tail = new Queue<string>();
      var p = new ProcessStartInfo("powershell.exe", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(Dir, "installer", "install.ps1") + "\" -Stage " + Steps[i] + " -Commit " + pin + " -NonInteractive -SkipBrowser -SkipComputerUse") { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = Dir };
      p.EnvironmentVariables["HERMES_HOME"] = Path.Combine(Dir, "engine");
      File.AppendAllText(log, "\n== " + Steps[i] + " " + DateTime.Now + "\n"); DataReceivedEventHandler h = (o, e) => { if (e.Data != null) lock (tail) { File.AppendAllText(log, e.Data + "\n"); tail.Enqueue(e.Data); if (tail.Count > 40) tail.Dequeue(); } };
      stage = new Process { StartInfo = p }; stage.OutputDataReceived += h; stage.ErrorDataReceived += h; stage.Start(); if (closing) { Stop(stage); return; } stage.BeginOutputReadLine(); stage.BeginErrorReadLine(); stage.WaitForExit();
      if (closing) return; if (stage.ExitCode != 0) { string t; lock (tail) t = string.Join(" ", tail).ToLower();
        var net = new[] { "resolve", "timed out", "timeout", "connect", "network", "ssl", "tls" }.Any(t.Contains);
        throw new Note(net ? W("i_net") : W("i_failed") + "\n" + log); } }
    if (Python() == null) throw new Note(W("i_lost")); File.WriteAllText(Path.Combine(Dir, "engine-ready.txt"), DateTime.Now.ToString("s")); }
  // Only a convenience: a computer that refuses a shortcut still gets a working desk.
  static void Shortcuts() {
    if (Env("BC_FRESH", "") + Env("BC_DIR", "") != "") return;
    foreach (var d in new[] { Environment.SpecialFolder.DesktopDirectory, Environment.SpecialFolder.Programs })
      try { ShellLink.Save(Path.Combine(Environment.GetFolderPath(d), W("app") + ".lnk"), Path.Combine(Dir, "BackroomCrew.exe"), Dir); }
      catch (Exception e) { File.AppendAllText(Path.Combine(Dir, "install-log.txt"), "\nshortcut: " + e.Message + "\n"); } }
  void Start() {
    Directory.CreateDirectory(Work); Directory.CreateDirectory(Path.Combine(Dir, "home"));
    var p = new ProcessStartInfo(Python(), "-X utf8 \"" + Path.Combine(Dir, "panel.py") + "\"") { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Dir };
    p.EnvironmentVariables["KIT_WORK"] = Work; p.EnvironmentVariables["KIT_LANG"] = Code; p.EnvironmentVariables["KIT_PORT"] = Port; p.EnvironmentVariables["KIT_PARENT"] = Process.GetCurrentProcess().Id.ToString();
    if (Alive()) throw new Note(W("i_other")); panel = Process.Start(p);
    for (int i = 0; i < 120 && !closing; i++) { if (Alive()) return; if (panel.HasExited) break; Thread.Sleep(700); }
    if (!closing) throw new Note(W("i_nostart")); }
  static void Stop(Process p) { try { if (p != null && !p.HasExited) Process.Start(new ProcessStartInfo("taskkill", "/T /F /PID " + p.Id) { CreateNoWindow = true, UseShellExecute = false }).WaitForExit(8000); } catch { } }
  void Bye(object o, FormClosingEventArgs e) {
    if (state == "install" && e.CloseReason == CloseReason.UserClosing && MessageBox.Show(W("i_quit"), "Backroom Crew", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) { e.Cancel = true; return; }
    closing = true; Hide(); if (tray != null) tray.Visible = false; if (state == "install") Stop(stage); if (panel == null || panel.HasExited) return;
    try { var q = (HttpWebRequest)WebRequest.Create(Url + "quit"); q.Method = "POST"; q.Headers["X-Kit"] = "1"; q.ContentLength = 0; q.Timeout = 3000; q.Proxy = null; q.GetResponse().Close(); } catch { }
    panel.WaitForExit(25000);   // if it is still there, it ends by itself: it watches this window
  }
  [STAThread] static void Main(string[] args) {
    bool first; using (var one = new Mutex(true, "BackroomCrew-" + Port, out first)) {
      Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
      // A second start shows the window that is already open; a newer file offers to replace it.
      using (var show = new EventWaitHandle(false, EventResetMode.AutoReset, "BackroomCrew-show-" + Port)) using (var quit = new EventWaitHandle(false, EventResetMode.AutoReset, "BackroomCrew-quit-" + Port)) {
        if (args.Contains("--quit")) { if (!first) quit.Set(); return; }
        App.Auto = args.Contains("--update"); App.Back = args.Contains("--back");
        if (!first) { if (!App.Auto && (Same() || MessageBox.Show(W("i_newer"), "Backroom Crew", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)) { show.Set(); return; }
          quit.Set(); try { first = one.WaitOne(40000); } catch (AbandonedMutexException) { first = true; } if (!first) { MessageBox.Show(W("i_other"), "Backroom Crew"); return; } }
        try { var app = new App(); var h = app.Handle; new Thread(() => { try { while (true) { var n = WaitHandle.WaitAny(new WaitHandle[] { show, quit }); app.BeginInvoke((Action)(() => { if (n == 1) app.Quit(); else if (app.desk != null) app.Open(""); else { app.Show(); app.WindowState = FormWindowState.Normal; app.Activate(); } })); } } catch (InvalidOperationException) { } }) { IsBackground = true }.Start(); Application.Run(app); }
        finally { one.ReleaseMutex(); } } } }
}
// Windows' own Unicode shortcut maker. WScript.Shell turns names like "AI 伙计" into "AI ??" when Windows itself runs in another language.
static class ShellLink {
  [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class Link { }
  [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")] interface ILink {
    void GetPath(IntPtr f, int n, IntPtr d, uint g); void GetIDList(out IntPtr p); void SetIDList(IntPtr p); void GetDescription(IntPtr s, int n); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetWorkingDirectory(IntPtr s, int n); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s); void GetArguments(IntPtr s, int n); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetHotkey(out short k); void SetHotkey(short k); void GetShowCmd(out int c); void SetShowCmd(int c); void GetIconLocation(IntPtr s, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r); void Resolve(IntPtr w, uint f); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s); }
  public static void Save(string lnk, string target, string dir) {
    var l = (ILink)new Link(); l.SetPath(target); l.SetWorkingDirectory(dir); ((System.Runtime.InteropServices.ComTypes.IPersistFile)l).Save(lnk, true); }
}
