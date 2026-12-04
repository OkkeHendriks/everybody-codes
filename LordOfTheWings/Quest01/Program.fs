open System
open System.IO
open Prelude

let root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."))
let nrs = Notes.load root 2026 1 1 |> Notes.ints

printfn "count: %d" nrs.Length

let answer =
    nrs
    |> Array.map (fun nr ->
        let x = int (ceil (sqrt (float nr)))
        let required = x * x
        required - nr)
    |> Array.sum

printfn "answer: %d" answer

let nrs2 = Notes.load root 2026 1 2 |> Notes.ints

printfn "count 2: %d" nrs2.Length

let answer2 =
    nrs2
    |> Array.map (fun nr ->
        // frame x^2 - (x-2)^2 = 4x - 4 must hold nr, so x = ceil((nr + 4) / 4), at least 3
        let x = max 3 ((nr + 7) / 4)
        let required = 4 * x - 4
        required - nr)
    |> Array.sum

printfn "answer 2: %d" answer2
