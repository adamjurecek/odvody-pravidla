// Podepíše soubory rules-YYYY.json klíčem z Klíčenky (položka „odvody-pravidla-podpis“)
// a vedle nich uloží rules-YYYY.json.sig (podpis Ed25519 v Base64).
// Použití: swift scripts/sign.swift          podepsat všechny soubory
//          swift scripts/sign.swift verify   jen ověřit stávající podpisy
import CryptoKit
import Foundation

let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
let publicKeys = ["A5JaLQ2/lVhRTz4tDGqU7vT0VMZk5HfXM0YJuvsLc48="]  // stejné jako OdvodyRulesPublicKeys v aplikaci
let verifyOnly = CommandLine.arguments.dropFirst().first == "verify"

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

func privateKey() -> Curve25519.Signing.PrivateKey {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/security")
    process.arguments = ["find-generic-password", "-s", "odvody-pravidla-podpis", "-w"]
    let pipe = Pipe()
    process.standardOutput = pipe
    do { try process.run() } catch { fail("Nejde spustit security: \(error)") }
    process.waitUntilExit()
    let text = String(decoding: pipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
    guard process.terminationStatus == 0, let raw = Data(base64Encoded: text),
          let key = try? Curve25519.Signing.PrivateKey(rawRepresentation: raw)
    else { fail("Klíč „odvody-pravidla-podpis“ v Klíčence chybí nebo je neplatný.") }
    guard publicKeys.contains(key.publicKey.rawRepresentation.base64EncodedString()) else {
        fail("Klíč v Klíčence neodpovídá veřejnému klíči v aplikaci.")
    }
    return key
}

let keys = publicKeys.compactMap { Data(base64Encoded: $0).flatMap { try? Curve25519.Signing.PublicKey(rawRepresentation: $0) } }
let files = (try? FileManager.default.contentsOfDirectory(atPath: root.path))?
    .filter { $0.range(of: #"^rules-\d{4}\.json$"#, options: .regularExpression) != nil }
    .sorted() ?? []
if files.isEmpty { fail("Žádný soubor rules-YYYY.json.") }

let key = verifyOnly ? nil : privateKey()
var failed = false
for name in files {
    let url = root.appendingPathComponent(name)
    let sigURL = root.appendingPathComponent(name + ".sig")
    guard let data = try? Data(contentsOf: url) else { fail("Nejde načíst \(name).") }
    if let key {
        let signature = try! key.signature(for: data).base64EncodedString() + "\n"
        try! Data(signature.utf8).write(to: sigURL, options: .atomic)
    }
    let text = (try? String(contentsOf: sigURL, encoding: .utf8))?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
    let ok = Data(base64Encoded: text).map { sig in keys.contains { $0.isValidSignature(sig, for: data) } } ?? false
    print("\(name): \(ok ? "podpis OK" : "PODPIS CHYBÍ NEBO NESEDÍ")")
    failed = failed || !ok
}
exit(failed ? 1 : 0)
