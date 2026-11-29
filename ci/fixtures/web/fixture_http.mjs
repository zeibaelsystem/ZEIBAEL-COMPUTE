// Shared lifecycle for reviewed local HTTP fixtures; never accepts a user host or port.
export async function listenLoopback(server) {
  await new Promise((resolve, reject) => {
    const onError = error => reject(error);
    server.once("error", onError);
    try {
      server.listen(0, "127.0.0.1", () => {
        server.off("error", onError);
        resolve();
      });
    } catch (error) {
      server.off("error", onError);
      reject(error);
    }
  });
  return "http://127.0.0.1:" + server.address().port;
}

export async function closeLoopback(server) {
  await new Promise((resolve, reject) =>
    server.close(error => error ? reject(error) : resolve()));
}
