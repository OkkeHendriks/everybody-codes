/// Shared helpers for the Everybody Codes quest solutions.
module Prelude

open System
open System.IO
open System.Net.Http
open System.Security.Cryptography
open System.Text
open System.Text.Json

module Notes =

    let private cdn = "https://everybody-codes.b-cdn.net/assets"
    let private api = "https://everybody.codes/api"

    /// Decrypts a hex-encoded AES-256-CBC payload. The IV is the first 16 characters of the key.
    let decrypt (key: string) (hex: string) : string =
        use aes = Aes.Create()
        aes.Mode <- CipherMode.CBC
        aes.Padding <- PaddingMode.PKCS7
        aes.Key <- Encoding.UTF8.GetBytes key
        aes.IV <- Encoding.UTF8.GetBytes(key.Substring(0, 16))
        let cipher = Convert.FromHexString hex
        use dec = aes.CreateDecryptor()
        Encoding.UTF8.GetString(dec.TransformFinalBlock(cipher, 0, cipher.Length))

    /// Encrypts text in the same format (used for offline testing of `decrypt`).
    let encrypt (key: string) (text: string) : string =
        use aes = Aes.Create()
        aes.Mode <- CipherMode.CBC
        aes.Padding <- PaddingMode.PKCS7
        aes.Key <- Encoding.UTF8.GetBytes key
        aes.IV <- Encoding.UTF8.GetBytes(key.Substring(0, 16))
        let plain = Encoding.UTF8.GetBytes text
        use enc = aes.CreateEncryptor()
        Convert.ToHexString(enc.TransformFinalBlock(plain, 0, plain.Length)).ToLowerInvariant()

    let private cachePath (root: string) event quest part =
        Path.Combine(root, "notes", string event, $"q%02d{quest}_p{part}.txt")

    let private fetch (event: int) (quest: int) (part: int) : string =
        let cookie =
            match Environment.GetEnvironmentVariable "EC_COOKIE" with
            | null | "" -> failwith "Set EC_COOKIE to the value of your 'everybody-codes' session cookie."
            | c -> c
        use http = new HttpClient()
        http.DefaultRequestHeaders.Add("Cookie", $"everybody-codes={cookie}")
        let getJson (url: string) = JsonDocument.Parse(http.GetStringAsync(url).Result).RootElement
        let seed = (getJson $"{api}/user/me").GetProperty("seed").GetInt32()
        let keys = getJson $"{api}/event/{event}/quest/{quest}"
        let key = keys.GetProperty($"key{part}").GetString()
        let notes = getJson $"{cdn}/{event}/{quest}/input/{seed}.json"
        decrypt key (notes.GetProperty(string part).GetString())

    /// Loads the notes for a quest part. Reads `notes/<event>/qNN_pP.txt` under `root`
    /// if present, otherwise downloads, decrypts and caches them there.
    let load (root: string) (event: int) (quest: int) (part: int) : string =
        let path = cachePath root event quest part
        if File.Exists path then
            File.ReadAllText path
        else
            let text = fetch event quest part
            Directory.CreateDirectory(Path.GetDirectoryName path) |> ignore
            File.WriteAllText(path, text)
            text

    /// Notes split into lines, with a trailing blank line removed.
    let lines (text: string) : string[] =
        text.ReplaceLineEndings("\n").TrimEnd('\n').Split('\n')

    /// Parses comma and/or whitespace separated integers.
    let ints (text: string) : int[] =
        text.Split([| ','; ' '; '\n'; '\r'; '\t' |], StringSplitOptions.RemoveEmptyEntries)
        |> Array.map int
