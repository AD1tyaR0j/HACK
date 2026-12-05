// Scopelight service worker: only receives files shared to the app (WhatsApp > Export chat > Scopelight).
// It does not cache pages. The shared file is handed to /app through IndexedDB and never uploaded.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

function putShared(file) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open("scopelight-share", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("files");
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction("files", "readwrite");
      tx.objectStore("files").put({ file, name: file.name, at: Date.now() }, "latest");
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    };
  });
}

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.pathname !== "/share") return;
  event.respondWith((async () => {
    try {
      const form = await event.request.formData();
      const file = form.getAll("chat").find((f) => f && f.size) || null;
      const text = form.get("text") || "";
      if (file) await putShared(file);
      else if (text) await putShared(new File([text], "shared.txt", { type: "text/plain" }));
      return Response.redirect("/app?shared=1", 303);
    } catch {
      return Response.redirect("/app?shared=failed", 303);
    }
  })());
});
