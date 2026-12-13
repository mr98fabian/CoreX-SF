// Compositor de capturas de App Store (ficha iOS, 2026-12-12).
// Toma las capturas reales del simulador (crudas/<tamaño>/, demo «María», datos ficticios)
// y compone PNG del MISMO tamaño exacto con titular + rótulo de ejemplo, con la paleta
// «Cobre a la vista» (tokens de frontend/src/styles/kx.css). No inventa pantallas ni cifras:
// cada número del titular se ve en su captura.
//
// Uso:  swift appstore/capturas/componer.swift appstore/capturas
// Salida: <dir>/tienda/<tamaño>/NN-*.png; el log imprime tamaño y rótulo de cada una.
import AppKit

let ROTULO = "Ejemplo con datos ficticios · cifras estimadas"

struct Slide { let n: String; let base: String; let kicker: String; let titular: String; let rotulo: Bool }

// Orden de la ficha: las 3 primeras son las que se ven en la búsqueda.
let SLIDES: [Slide] = [
    Slide(n: "01", base: "02-inicio-mision-del-dia", kicker: "Tu misión de hoy", titular: "Hoy sabes qué pagar: [$233.94].", rotulo: true),
    Slide(n: "02", base: "07-calendario", kicker: "Calendario de deuda", titular: "Cada corte, en su fecha. Sin sorpresas.", rotulo: true),
    Slide(n: "03", base: "08-plan", kicker: "Plan de ataque", titular: "Primero, la deuda que más te cobra.", rotulo: true),
    Slide(n: "04", base: "09-cuentas", kicker: "Cuentas", titular: "Todas tus deudas en una sola vista.", rotulo: true),
    Slide(n: "05", base: "05-el-juez", kicker: "Juez de compras", titular: "Antes de comprar, mira cuánto te cuesta.", rotulo: true),
    Slide(n: "06", base: "06-reloj-del-dinero", kicker: "Reloj de dinero", titular: "Lo que te sobra al día: [$28.03].", rotulo: true),
    Slide(n: "07", base: "01-login", kicker: "Entra en segundos", titular: "Continúa con Apple, Google o tu correo.", rotulo: false),
    // PROVISIONAL: la tarjeta de pago dice «aún no disponible» hasta que RevenueCat devuelva el
    // producto. Re-capturar 03-planes con el precio real antes de subir esta.
    Slide(n: "08", base: "03-planes", kicker: "Planes", titular: "Gratis o KoreX Anual. Sin letra chica.", rotulo: true),
]

func rgb(_ hex: UInt32) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
            blue: CGFloat(hex & 0xFF) / 255, alpha: 1)
}
let BG = rgb(0x020617), SURFACE = rgb(0x111C33), LINE = rgb(0x2C3D5E)
let INK = rgb(0xF5F2EC), INK2 = rgb(0xAEB9CB), INK3 = rgb(0x8C9AB0), AMBER = rgb(0xFBBF24)
let STRIPE = [rgb(0xFDE68A), rgb(0xFBBF24), rgb(0xF59E0B), rgb(0xD97706)]

func serif(_ size: CGFloat) -> NSFont {
    let base = NSFont.systemFont(ofSize: size, weight: .regular)
    if let d = base.fontDescriptor.withDesign(.serif), let f = NSFont(descriptor: d, size: size) { return f }
    return base
}

/// "[...]" se pinta en ámbar: el número héroe.
func titularString(_ raw: String, size: CGFloat) -> NSAttributedString {
    let out = NSMutableAttributedString()
    let para = NSMutableParagraphStyle(); para.lineHeightMultiple = 1.02; para.lineBreakMode = .byWordWrapping
    var amber = false, chunk = ""
    func flush() {
        guard !chunk.isEmpty else { return }
        out.append(NSAttributedString(string: chunk, attributes: [.font: serif(size), .foregroundColor: amber ? AMBER : INK,
                                                                   .paragraphStyle: para, .kern: -size * 0.012]))
        chunk = ""
    }
    for ch in raw { if ch == "[" { flush(); amber = true } else if ch == "]" { flush(); amber = false } else { chunk.append(ch) } }
    flush()
    return out
}

func compose(_ s: Slide, src: URL, dst: URL) throws -> (Int, Int) {
    let data = try Data(contentsOf: src)
    guard let shotRep = NSBitmapImageRep(data: data) else {
        throw NSError(domain: "componer", code: 1, userInfo: [NSLocalizedDescriptionKey: "no se pudo leer \(src.path)"])
    }
    let W = shotRep.pixelsWide, H = shotRep.pixelsHigh
    let k = CGFloat(W) / 1320.0
    guard let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 3,
                                     hasAlpha: false, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32) else {
        throw NSError(domain: "componer", code: 2)
    }
    rep.size = NSSize(width: W, height: H) // 1 punto = 1 píxel
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    let ctx = NSGraphicsContext.current!
    ctx.imageInterpolation = .high
    let Wf = CGFloat(W), Hf = CGFloat(H)
    // AppKit: origen abajo a la izquierda. y(top) convierte desde arriba.
    func y(_ top: CGFloat, _ h: CGFloat) -> CGFloat { Hf - top - h }

    BG.setFill(); NSRect(x: 0, y: 0, width: Wf, height: Hf).fill()

    let margin = 104 * k
    var top = 150 * k
    // franja de cobre
    let stripe = NSRect(x: margin, y: y(top, 8 * k), width: 120 * k, height: 8 * k)
    NSGradient(colors: STRIPE)!.draw(in: NSBezierPath(roundedRect: stripe, xRadius: 4 * k, yRadius: 4 * k), angle: 0)
    top += 8 * k + 40 * k
    // kicker
    let kickerAttrs: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 34 * k, weight: .semibold), .foregroundColor: INK2, .kern: 34 * k * 0.14]
    let kicker = NSAttributedString(string: s.kicker.uppercased(), attributes: kickerAttrs)
    kicker.draw(at: NSPoint(x: margin, y: y(top, kicker.size().height)))
    top += kicker.size().height + 26 * k
    // titular
    let tit = titularString(s.titular, size: 104 * k)
    let box = tit.boundingRect(with: NSSize(width: Wf - 2 * margin, height: 2000 * k), options: [.usesLineFragmentOrigin, .usesFontLeading])
    tit.draw(with: NSRect(x: margin, y: y(top, ceil(box.height)), width: Wf - 2 * margin, height: ceil(box.height)), options: [.usesLineFragmentOrigin, .usesFontLeading])
    top += ceil(box.height) + 64 * k

    // pantalla en marco, tan grande como quepa sobre el rótulo
    let bottomReserve: CGFloat = 130 * k
    let pad = 16 * k
    let availH = Hf - top - bottomReserve - 2 * pad
    let imgH = availH, imgW = imgH * CGFloat(W) / CGFloat(H)
    let frame = NSRect(x: (Wf - imgW) / 2 - pad, y: y(top, imgH + 2 * pad), width: imgW + 2 * pad, height: imgH + 2 * pad)
    SURFACE.setFill()
    let framePath = NSBezierPath(roundedRect: frame, xRadius: 76 * k, yRadius: 76 * k)
    framePath.fill(); LINE.setStroke(); framePath.lineWidth = 3 * k; framePath.stroke()
    let imgRect = frame.insetBy(dx: pad, dy: pad)
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(roundedRect: imgRect, xRadius: 60 * k, yRadius: 60 * k).addClip()
    shotRep.draw(in: imgRect, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: false, hints: [.interpolation: NSImageInterpolation.high.rawValue])
    NSGraphicsContext.restoreGraphicsState()

    if s.rotulo {
        let r = NSAttributedString(string: ROTULO, attributes: [.font: NSFont.systemFont(ofSize: 32 * k, weight: .medium), .foregroundColor: INK3])
        r.draw(at: NSPoint(x: (Wf - r.size().width) / 2, y: 52 * k))
    }
    NSGraphicsContext.restoreGraphicsState()
    guard let png = rep.representation(using: .png, properties: [:]) else { throw NSError(domain: "componer", code: 3) }
    try png.write(to: dst)
    return (W, H)
}

let root = URL(fileURLWithPath: CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "appstore/capturas")
var fallos = 0
for size in ["6.9", "6.5"] {
    let srcDir = root.appendingPathComponent("crudas/\(size)")
    let outDir = root.appendingPathComponent("tienda/\(size)")
    try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
    for s in SLIDES {
        let src = srcDir.appendingPathComponent("\(s.base).png")
        let dst = outDir.appendingPathComponent("\(s.n)-\(s.base.split(separator: "-").dropFirst().joined(separator: "-")).png")
        do {
            let (w, h) = try compose(s, src: src, dst: dst)
            print("ok \(size) \(dst.lastPathComponent) \(w)x\(h) rotulo=\(s.rotulo)")
        } catch { fallos += 1; print("FALLO \(size) \(s.base): \(error)") }
    }
}
exit(fallos == 0 ? 0 : 1)
