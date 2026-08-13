export interface QueuedEvent {
  id?: string;
  idempotency_key: string;
  event_type: 'CHECK_IN' | 'CHECK_OUT';
  client_timestamp: string;
  latitude: number;
  longitude: number;
  gps_accuracy: number;
  device_fingerprint: string;
  signature: string;
  sync_status: 'pending' | 'syncing' | 'synced' | 'failed';
  retry_count: number;
}

const DB_NAME = 'upf-attendance-db';
const DB_VERSION = 1;

export function initIndexedDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof window === 'undefined') return;
    const request = indexedDB.open(DB_NAME, DB_VERSION);

    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);

    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains('attendance_queue')) {
        db.createObjectStore('attendance_queue', { keyPath: 'idempotency_key' });
      }
      if (!db.objectStoreNames.contains('sync_metadata')) {
        db.createObjectStore('sync_metadata', { keyPath: 'key' });
      }
      if (!db.objectStoreNames.contains('user_session')) {
        db.createObjectStore('user_session', { keyPath: 'key' });
      }
      if (!db.objectStoreNames.contains('station_cache')) {
        db.createObjectStore('station_cache', { keyPath: 'id' });
      }
    };
  });
}

export async function addToQueue(event: QueuedEvent): Promise<void> {
  const db = await initIndexedDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('attendance_queue', 'readwrite');
    const store = tx.objectStore('attendance_queue');
    const request = store.put(event);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
  });
}

export async function getQueue(): Promise<QueuedEvent[]> {
  const db = await initIndexedDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('attendance_queue', 'readonly');
    const store = tx.objectStore('attendance_queue');
    const request = store.getAll();
    request.onsuccess = () => resolve(request.result || []);
    request.onerror = () => reject(request.error);
  });
}

export async function deleteFromQueue(idempotencyKey: string): Promise<void> {
  const db = await initIndexedDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('attendance_queue', 'readwrite');
    const store = tx.objectStore('attendance_queue');
    const request = store.delete(idempotencyKey);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
  });
}

export async function updateQueueItem(event: QueuedEvent): Promise<void> {
  const db = await initIndexedDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('attendance_queue', 'readwrite');
    const store = tx.objectStore('attendance_queue');
    const request = store.put(event);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
  });
}
