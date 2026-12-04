open System
open System.IO
open Prelude

let root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."))
let ns = Notes.load root 2026 1 1 |> Notes.ints

printfn "count: %d" ns.Length

let a =
    ns
    |> Array.map (fun n ->
        let x = int (ceil (sqrt (float n)))
        let r = x * x
        r - n)
    |> Array.sum

printfn "answer: %d" a
