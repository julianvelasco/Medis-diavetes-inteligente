const CACHE_NAME = 'empoderamiento-v1';
const OFFLINE_URL = '/offline.html';

const PRECACHE_ASSETS = [
  '/',
  '/index.html',
  '/manifest.json',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(PRECACHE_ASSETS);
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME)
          .map((name) => caches.delete(name))
      );
    })
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request).catch(() => {
        return caches.match(OFFLINE_URL);
      })
    );
  }
});

self.addEventListener('push', (event) => {
  let data = {
    title: 'Empoderamiento Saludable',
    body: 'Nueva notificacion',
    icon: '/icons/icon-192.png',
    badge: '/icons/badge-72.png',
    tag: 'general',
    data: {},
    urgency: 'normal',
    priority: 'high',
  };

  try {
    if (event.data) {
      const payload = event.data.json();
      data = {
        title: payload.title || data.title,
        body: payload.body || data.body,
        icon: payload.icon || data.icon,
        badge: payload.badge || data.badge,
        tag: payload.tag || data.tag,
        data: payload.data || {},
        urgency: payload.urgency || data.urgency,
        priority: payload.priority || data.priority,
      };
    }
  } catch (e) {
    data.body = event.data ? event.data.text() : data.body;
  }

  const isCritical = data.tag === 'glucose-critical' || data.data?.alert === 'critical';
  const isWarning = data.tag === 'glucose-alert' || data.data?.alert === 'warning';

  let vibratePattern;
  let requireInteraction;
  let urgency;

  if (isCritical) {
    vibratePattern = [500, 200, 500, 200, 1000, 200, 500];
    requireInteraction = true;
    urgency = 'critical';
  } else if (isWarning) {
    vibratePattern = [300, 150, 300];
    requireInteraction = false;
    urgency = 'high';
  } else {
    vibratePattern = [100, 50, 100];
    requireInteraction = false;
    urgency = 'normal';
  }

  const options = {
    body: data.body,
    icon: data.icon,
    badge: data.badge,
    tag: data.tag,
    data: data.data,
    vibrate: vibratePattern,
    requireInteraction,
    urgency,
    priority: isCritical ? 1 : 0,
    actions: [
      { action: 'view', title: 'Ver' },
      { action: 'dismiss', title: 'Descartar' },
    ],
    timestamp: Date.now(),
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  if (event.action === 'dismiss') return;

  const urlToOpen = event.notification.data?.url || '/dashboard';

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if (client.url.includes(self.location.origin) && 'focus' in client) {
          client.focus();
          client.postMessage({
            type: 'NOTIFICATION_CLICK',
            data: event.notification.data,
          });
          return;
        }
      }
      if (clients.openWindow) {
        return clients.openWindow(urlToOpen);
      }
    })
  );
});

self.addEventListener('notificationclose', (event) => {
  console.log('Notificacion cerrada:', event.notification.tag);
});

self.addEventListener('message', (event) => {
  if (event.data?.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('error', (event) => {
  console.error('Service Worker error:', event.error);
});