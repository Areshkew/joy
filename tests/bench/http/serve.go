// The HTTP server of tests/bench/compare_http.py in Go, with net/http.
//
//	serve <port>
//
// It answers /plaintext, and /users/<id>/posts/<id> with both ids as JSON.
package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os"
	"strconv"
)

type userPost struct {
	User string `json:"user"`
	Post string `json:"post"`
}

func send(w http.ResponseWriter, kind string, body []byte) {
	h := w.Header()
	h.Set("Server", "go")
	h.Set("Content-Type", kind)
	h.Set("Content-Length", strconv.Itoa(len(body)))
	w.Write(body)
}

func main() {
	hello := []byte("Hello, World!")
	mux := http.NewServeMux()
	mux.HandleFunc("GET /plaintext", func(w http.ResponseWriter, r *http.Request) { send(w, "text/plain", hello) })
	mux.HandleFunc("GET /users/{user}/posts/{post}", func(w http.ResponseWriter, r *http.Request) {
		body, _ := json.Marshal(userPost{r.PathValue("user"), r.PathValue("post")})
		send(w, "application/json", body)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:"+os.Args[1], mux))
}
