/* DO IT NOW service worker.
 * Never cache authenticated HTML, API responses, or user-generated content.
 */
"use strict";

const CACHE_NAME = "doitnow-static-v1";
const OFFLINE_URL = "/static/pwa/offline.html";
const PRECACHE_URLS = [
  OFFLINE_URL,
  "/static/pwa/icon-192.svg",
  "/static/pwa/icon-512.svg",
  "/static/pwa/icon-maskable.svg"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key.startsWith("doitnow-static-") && key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(async () => {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match(OFFLINE_URL)) || Response.error();
      })
    );
    return;
  }

  // Cache only same-origin static assets. Dynamic application routes and
  // authenticated responses are deliberately network-only.
  if (url.pathname.startsWith("/static/")) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      try {
        const response = await fetch(request);
        if (response.ok && response.type === "basic") {
          await cache.put(request, response.clone());
        }
        return response;
      } catch (error) {
        return (await cache.match(request)) || Response.error();
      }
    })());
  }
});
