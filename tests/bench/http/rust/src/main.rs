// The HTTP server of tests/bench/compare_http.py in Rust, with hyper and tokio.
//
//     serve <port>
//
// It answers /plaintext, and /users/<id>/posts/<id> with both ids as JSON.

use http_body_util::Full;
use hyper::body::{Bytes, Incoming};
use hyper::service::service_fn;
use hyper::{Method, Request, Response, StatusCode};
use hyper_util::rt::TokioIo;
use std::convert::Infallible;

#[derive(serde::Serialize)]
struct UserPost<'a> {
    user: &'a str,
    post: &'a str,
}

fn send(status: StatusCode, kind: &'static str, body: Bytes) -> Response<Full<Bytes>> {
    Response::builder().status(status).header("server", "rust").header("content-type", kind).body(Full::new(body)).unwrap()
}

async fn answer(q: Request<Incoming>) -> Result<Response<Full<Bytes>>, Infallible> {
    if q.method() != Method::GET {
        return Ok(send(StatusCode::METHOD_NOT_ALLOWED, "text/plain", Bytes::new()));
    }
    let path = q.uri().path();
    if path == "/plaintext" {
        return Ok(send(StatusCode::OK, "text/plain", Bytes::from_static(b"Hello, World!")));
    }
    if let Some((user, post)) = path.strip_prefix("/users/").and_then(|rest| rest.split_once("/posts/")) {
        let body = serde_json::to_vec(&UserPost { user, post }).unwrap();
        return Ok(send(StatusCode::OK, "application/json", Bytes::from(body)));
    }
    Ok(send(StatusCode::NOT_FOUND, "text/plain", Bytes::new()))
}

fn main() {
    let port = std::env::args().nth(1).unwrap();
    let system = tokio::runtime::Builder::new_multi_thread().enable_io().build().unwrap();
    system.block_on(async {
        let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
        loop {
            let (stream, _) = listener.accept().await.unwrap();
            stream.set_nodelay(true).unwrap();
            tokio::spawn(async move {
                let _ = hyper::server::conn::http1::Builder::new().serve_connection(TokioIo::new(stream), service_fn(answer)).await;
            });
        }
    });
}
