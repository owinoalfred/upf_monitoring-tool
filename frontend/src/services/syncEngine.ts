import axios from 'axios';
import { getQueue, updateQueueItem, deleteFromQueue } from '../utils/indexedDB';

const API_BASE_URL = 'http://localhost:8000/api';

export async function flushOfflineQueue(token: string): Promise<number> {
  const queue = await getQueue();
  const pending = queue.filter(item => item.sync_status === 'pending' || item.sync_status === 'failed');
  if (pending.length === 0) return 0;

  let successfulSyncs = 0;

  for (const event of pending) {
    try {
      event.sync_status = 'syncing';
      await updateQueueItem(event);

      const payload = {
        event_type: event.event_type,
        client_timestamp: event.client_timestamp,
        latitude: event.latitude,
        longitude: event.longitude,
        gps_accuracy: event.gps_accuracy,
        device_fingerprint: event.device_fingerprint,
        idempotency_key: event.idempotency_key,
        signature: event.signature,
        sync_status: 'OFFLINE_SYNCED'
      };

      const res = await axios.post(`${API_BASE_URL}/attendance/submit/`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });

      if (res.status === 201 || res.status === 200) {
        await deleteFromQueue(event.idempotency_key);
        successfulSyncs++;
      }
    } catch (error: any) {
      console.error('Failed to sync event:', event.idempotency_key, error);
      event.sync_status = 'failed';
      event.retry_count = (event.retry_count || 0) + 1;
      await updateQueueItem(event);
    }
  }

  return successfulSyncs;
}
