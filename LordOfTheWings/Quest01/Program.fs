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
        // smallest x >= 3 whose frame x^2 - (x-2)^2 holds nr
        let x = Seq.initInfinite ((+) 3) |> Seq.find (fun x -> x * x - (x - 2) * (x - 2) >= nr)
        let required = x * x - (x - 2) * (x - 2)
        required - nr)
    |> Array.sum

printfn "answer 2: %d" answer2
