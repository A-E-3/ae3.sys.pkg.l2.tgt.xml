// Runs a page script in a real WebKit engine, offscreen, with no window on the
// desktop and no Safari automation setting.
//
// The document is the one the caller supplies and the base URL is the served
// host, so the page's own script and stylesheet URLs resolve there. A page that
// calls window.stop() during parse cancels its own navigation, so the reading is
// taken on a clock rather than on a load callback.
//
// Usage: wk-paint --html <path> --base <https-url> --js <path> [--width 1280] [--height 800] [--settle-ms 4000]
// Exit 0 = a reading was taken, 2 = the document or the engine failed, 3 = no answer in time.

import Cocoa
import WebKit

let args = CommandLine.arguments
func arg(_ name: String) -> String? {
    guard let i = args.firstIndex(of: name), i + 1 < args.count else { return nil }
    return args[i + 1]
}

guard let htmlPath = arg("--html"), let base = arg("--base"), let jsPath = arg("--js") else {
    print("ERROR: --html, --base and --js are required"); exit(2)
}
let width = Double(arg("--width") ?? "1280")!
let height = Double(arg("--height") ?? "800")!
let settleMs = Double(arg("--settle-ms") ?? "4000")!

guard let html = try? String(contentsOfFile: htmlPath, encoding: .utf8) else {
    print("ERROR: could not read the document at \(htmlPath)"); exit(2)
}
guard let jsText = try? String(contentsOfFile: jsPath, encoding: .utf8), !jsText.isEmpty else {
    print("ERROR: could not read the page script at \(jsPath)"); exit(2)
}
guard let baseURL = URL(string: base) else { print("ERROR: --base is not a URL"); exit(2) }

// The page script is a statement list with a top-level return, so it is wrapped
// in a function and its value serialised. Its text is never altered.
let wrapped = "JSON.stringify((function(){ \(jsText) })())"

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let view = WKWebView(frame: NSRect(x: 0, y: 0, width: width, height: height),
                     configuration: WKWebViewConfiguration())

// The delegate only records what the engine reported. It never ends the run:
// window.stop() cancels the navigation and would otherwise look like a failure.
final class Nav: NSObject, WKNavigationDelegate {
    static var noticed: [String] = []
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        Nav.noticed.append("didFail: \((error as NSError).code) \(error.localizedDescription)")
    }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        Nav.noticed.append("didFailProvisional: \((error as NSError).code) \(error.localizedDescription)")
    }
}

let nav = Nav()
view.navigationDelegate = nav
view.loadHTMLString(html, baseURL: baseURL)
DispatchQueue.main.asyncAfter(deadline: .now() + settleMs / 1000.0) {
    if !Nav.noticed.isEmpty { print("NAV-NOTES: \(Nav.noticed.joined(separator: " | "))") }
    view.evaluateJavaScript(wrapped) { result, error in
        if let error = error {
            print("JS-ERROR: \(error.localizedDescription)"); exit(2)
        }
        print("JS-RESULT: \(result as? String ?? "null")")
        exit(0)
    }
}
DispatchQueue.main.asyncAfter(deadline: .now() + 45) { print("TIMEOUT: the engine never answered"); exit(3) }
app.run()
