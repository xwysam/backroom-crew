// The app window. It needs Microsoft's WebView2 component, which is part of Windows 11 and most Windows 10 computers.
using System; using System.Net; using System.Text; using System.Threading; using System.Diagnostics; using System.Drawing; using System.IO; using System.Linq; using System.Runtime.InteropServices; using System.Threading.Tasks; using System.Windows.Forms; using Microsoft.Web.WebView2.Core; using Microsoft.Web.WebView2.WinForms;
// The app window: our own bar, no address line, and an icon next to the clock. The pages inside come from the desk on this computer.
class Desk : Form {
  readonly WebView2 web = new WebView2(); readonly string url, dir, work; readonly Action<string, string> note; public bool Leaving; bool ready;
  [StructLayout(LayoutKind.Sequential)] struct Box { public int L, T, R, B; }
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  public static void Dark(IntPtr h) { try { int on = 1, line = 0x4a3a2b; DwmSetWindowAttribute(h, 20, ref on, 4); DwmSetWindowAttribute(h, 34, ref line, 4); } catch { } }
  public Desk(string url, string dir, string work, Action<string, string> note) {
    this.url = url; this.dir = dir; this.work = Path.GetFullPath(work); this.note = note; BackColor = Color.FromArgb(10, 24, 29); Text = "Backroom Crew"; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); StartPosition = FormStartPosition.Manual; MinimumSize = new Size(420, 520);
    var a = Screen.PrimaryScreen.WorkingArea; var z = new Size(Math.Min(1440, a.Width * 92 / 100), Math.Min(920, a.Height * 92 / 100)); Bounds = new Rectangle(a.X + (a.Width - z.Width) / 2, a.Y + (a.Height - z.Height) / 2, z.Width, z.Height);
    try { var n = File.ReadAllText(Mark).Split(' ').Select(int.Parse).ToArray(); var r = new Rectangle(n[0], n[1], n[2], n[3]); if (Screen.AllScreens.Any(s => { var c = Rectangle.Intersect(s.WorkingArea, r); return c.Width > 300 && c.Height > 200; })) Bounds = r; if (n[4] == 1) WindowState = FormWindowState.Maximized; } catch { }
    Padding = new Padding(0, 4, 0, 0); web.Dock = DockStyle.Fill; web.DefaultBackgroundColor = BackColor; Controls.Add(web); Activated += delegate { if (ready) web.Focus(); };
    FormClosing += (o, e) => { Save(); if (!Leaving && (e.CloseReason == CloseReason.UserClosing || e.CloseReason == CloseReason.TaskManagerClosing)) { e.Cancel = true; Hide(); note(null, null); } }; }
  string Mark { get { return Path.Combine(dir, "window", "place.txt"); } }
  void Save() { try { var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds; Directory.CreateDirectory(Path.GetDirectoryName(Mark)); File.WriteAllText(Mark, r.X + " " + r.Y + " " + r.Width + " " + r.Height + " " + (WindowState == FormWindowState.Maximized ? 1 : 0)); } catch { } }
  protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); Dark(Handle); }
  protected override void WndProc(ref Message m) {
    if (m.Msg == 0x83 && m.WParam != IntPtr.Zero) {   // no system title bar: the page draws its own; the thin side borders stay, so resizing and snapping work as usual
      var top = ((Box)Marshal.PtrToStructure(m.LParam, typeof(Box))).T; base.WndProc(ref m); var b = (Box)Marshal.PtrToStructure(m.LParam, typeof(Box)); b.T = top + (WindowState == FormWindowState.Maximized ? GetSystemMetrics(33) + GetSystemMetrics(92) : 0); Marshal.StructureToPtr(b, m.LParam, false); m.Result = IntPtr.Zero; return; }
    base.WndProc(ref m);
    if (m.Msg == 0x84 && (int)m.Result == 1 && WindowState == FormWindowState.Normal) { var y = PointToClient(new Point((int)(m.LParam.ToInt64() & 0xffffffff))).Y; if (y < 4) m.Result = (IntPtr)12; } }
  bool Ours(string u) { return u != null && u.StartsWith(url, StringComparison.OrdinalIgnoreCase); }
  static void Outside(string u) { Uri x; if (Uri.TryCreate(u, UriKind.Absolute, out x) && (x.Scheme == "https" || x.Scheme == "http")) try { Process.Start(x.AbsoluteUri); } catch { } }
  // Only kinds of file that are read, never run, open directly. Everything else is shown in its folder.
  static readonly string[] Safe = { ".txt", ".md", ".csv", ".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".json", ".html", ".htm" };
  void OpenFile(string u) {
    try { var f = Path.GetFullPath(Path.Combine(work, Uri.UnescapeDataString(new Uri(u).AbsolutePath.Substring(6)))); if (!f.StartsWith(work + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) || !File.Exists(f)) { Outside(u); return; }
      if (Safe.Contains(Path.GetExtension(f).ToLowerInvariant())) try { Process.Start(f); return; } catch (System.ComponentModel.Win32Exception) { }
      Process.Start("explorer.exe", "/select,\"" + f + "\""); } catch (ArgumentException) { } }
  public async Task Go(string page) {
    if (!ready) {
      var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(dir, "window")); await web.EnsureCoreWebView2Async(env); var c = web.CoreWebView2; var s = c.Settings;
      s.AreDevToolsEnabled = false; s.IsStatusBarEnabled = false; s.AreBrowserAcceleratorKeysEnabled = false; s.IsSwipeNavigationEnabled = false; s.IsPasswordAutosaveEnabled = false; s.IsGeneralAutofillEnabled = false; s.IsNonClientRegionSupportEnabled = true; s.AreHostObjectsAllowed = false;
      c.NewWindowRequested += (o, e) => { e.Handled = true; if (Ours(e.Uri) && e.Uri.Substring(url.Length).StartsWith("file/")) OpenFile(e.Uri); else Outside(e.Uri); };
      c.NavigationStarting += (o, e) => { if (!Ours(e.Uri)) { e.Cancel = true; Outside(e.Uri); } };
      c.PermissionRequested += (o, e) => { e.State = Ours(e.Uri) && e.PermissionKind == CoreWebView2PermissionKind.Microphone ? CoreWebView2PermissionState.Allow : CoreWebView2PermissionState.Deny; };
      c.DocumentTitleChanged += delegate { Text = c.DocumentTitle; };
      c.WebMessageReceived += (o, e) => { if (!Ours(e.Source)) return; string t; try { t = e.TryGetWebMessageAsString(); } catch (ArgumentException) { return; }
        if (t == "min") WindowState = FormWindowState.Minimized; if (t == "max") WindowState = WindowState == FormWindowState.Maximized ? FormWindowState.Normal : FormWindowState.Maximized; if (t == "close") BeginInvoke((Action)Close);
        if (t != null && t.StartsWith("note\n")) { var p = t.Split(new[] { '\n' }, 3); if (p.Length == 3 && (!Visible || ActiveForm != this)) note(p[1], p[2]); } };
      ready = true; }
    web.CoreWebView2.Navigate(url + page); }
  public void Front() { if (!Visible) Show(); if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal; Activate(); BringToFront(); }
}
// While the lead uses the computer: one line, pause and stop, on top of all windows. It never takes the focus, and pictures of the screen do not show it.
class Rail : Form {
  readonly string url; readonly Label text = new Label(); readonly Button hold = new Button(), stop = new Button(); readonly System.Windows.Forms.Timer clock = new System.Windows.Forms.Timer(); bool asking; string code = ""; bool held;
  [DllImport("user32.dll")] static extern bool SetWindowDisplayAffinity(IntPtr h, uint a);
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x08000000 | 0x80 | 0x8; return p; } }
  public Rail(string url) {
    this.url = url; Text = "Backroom Crew"; FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; TopMost = true; StartPosition = FormStartPosition.Manual; BackColor = Color.FromArgb(28, 80, 56); ForeColor = Color.White; Font = new Font("Microsoft YaHei UI", 11f);
    AutoScaleMode = AutoScaleMode.Dpi; AutoScaleDimensions = new SizeF(96, 96); ClientSize = new Size(640, 52); text.SetBounds(16, 4, 388, 44); text.TextAlign = ContentAlignment.MiddleLeft; text.AutoEllipsis = true; hold.SetBounds(412, 7, 106, 38); stop.SetBounds(526, 7, 106, 38);
    foreach (var b in new[] { hold, stop }) { b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.ForeColor = Color.White; b.TabStop = false; } hold.BackColor = Color.FromArgb(52, 112, 84); stop.BackColor = Color.FromArgb(150, 52, 36);
    hold.Click += delegate { Tell("drive/hold", held ? "{\"on\":false}" : "{\"on\":true}"); }; stop.Click += delegate { Tell("stop", "{}"); }; Controls.AddRange(new Control[] { text, hold, stop });
    var h = Handle; clock.Interval = 1000; clock.Tick += delegate { Look(); }; clock.Start(); }
  protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); try { SetWindowDisplayAffinity(Handle, 0x11); } catch { } }
  void Look() {
    if (asking) return; asking = true;
    ThreadPool.QueueUserWorkItem(delegate { var t = ""; try { var q = (HttpWebRequest)WebRequest.Create(url + "drive/bar"); q.Proxy = null; q.Timeout = 3000; using (var r = q.GetResponse()) using (var s = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) t = s.ReadToEnd(); } catch { }
      try { BeginInvoke((Action)(() => { asking = false; Draw(t); })); } catch (InvalidOperationException) { } }); }
  void Draw(string t) {
    var p = t.Split('\n'); if (p.Length < 5) { if (Visible) Hide(); return; }
    if (code != p[3]) { code = p[3]; Font = new Font(code == "ja" ? "Yu Gothic UI" : code == "ko" ? "Malgun Gothic" : code == "zh-TW" ? "Microsoft JhengHei UI" : "Microsoft YaHei UI", 11f); }
    text.Text = p[0]; hold.Text = p[1]; stop.Text = p[2]; held = p[4] == "hold"; BackColor = p[4] == "" ? Color.FromArgb(28, 80, 56) : Color.FromArgb(98, 74, 22);
    if (!Visible) { var a = Screen.PrimaryScreen.WorkingArea; Location = new Point(a.X + (a.Width - Width) / 2, a.Y + 8); Show(); } }
  void Tell(string way, string body) {
    ThreadPool.QueueUserWorkItem(delegate { try { var q = (HttpWebRequest)WebRequest.Create(url + way); q.Method = "POST"; q.Proxy = null; q.Timeout = 8000; q.ContentType = "application/json"; q.Headers["X-Kit"] = "1"; var b = Encoding.UTF8.GetBytes(body); using (var s = q.GetRequestStream()) s.Write(b, 0, b.Length); using (q.GetResponse()) { } } catch { } }); }
}
