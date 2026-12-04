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
