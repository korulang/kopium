tor log-line { path: string, text: string }
log-line = open(path)
| ok h |> append(handle: h, text)
    | ok |> close(handle: h)