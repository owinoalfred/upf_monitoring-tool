import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { addToQueue } from '../utils/indexedDB';
import { flushOfflineQueue } from '../services/syncEngine';

const API_BASE_URL = 'http://localhost:8000/api';

export default function AppIndex() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [token, setToken] = useState('');
  const [userRole, setUserRole] = useState('');
  const [offline, setOffline] = useState(false);
  const [log, setLog] = useState<string[]>([]);
  const [location, setLocation] = useState<{ lat: number; lon: number; acc: number } | null>(null);
  const [activeStation, setActiveStation] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);

  // Monitoring Network State
  useEffect(() => {
    if (typeof window !== 'undefined') {
      setOffline(!navigator.onLine);
      const goOnline = () => {
        setOffline(false);
        addLog('App detected ONLINE state.');
      };
      const goOffline = () => {
        setOffline(true);
        addLog('App detected OFFLINE state.');
      };
      window.addEventListener('online', goOnline);
      window.addEventListener('offline', goOffline);
      return () => {
        window.removeEventListener('online', goOnline);
        window.removeEventListener('offline', goOffline);
      };
    }
  }, []);

  const addLog = (msg: string) => {
    setLog((prev) => [`[${new Date().toLocaleTimeString()}] ${msg}`, ...prev]);
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      addLog('Attempting login...');
      const res = await axios.post(`${API_BASE_URL}/auth/login/`, { username, password });
      setToken(res.data.access || res.data.token);
      setUserRole(res.data.user.role);
      addLog(`Logged in successfully as ${res.data.user.username} (${res.data.user.role})`);
      fetchProfileAndStation(res.data.access || res.data.token);
    } catch (err: any) {
      addLog(`Login Failed: ${err.response?.data?.detail || err.message}`);
    }
  };

  const fetchProfileAndStation = async (authToken: string) => {
    try {
      const profileRes = await axios.get(`${API_BASE_URL}/officers/me/`, {
        headers: { Authorization: `Bearer ${authToken}` }
      });
      addLog(`Retrieved Officer Profile. Station: ${profileRes.data.station_name}`);
      setActiveStation(profileRes.data);
      fetchHistory(authToken);
    } catch (err: any) {
      addLog(`Failed to fetch profile: ${err.message}`);
    }
  };

  const fetchHistory = async (authToken: string) => {
    try {
      const res = await axios.get(`${API_BASE_URL}/attendance/`, {
        headers: { Authorization: `Bearer ${authToken}` }
      });
      setHistory(res.data.results || res.data);
    } catch (err: any) {
      addLog(`Failed to load attendance history: ${err.message}`);
    }
  };

  const requestGPS = (): Promise<{ lat: number; lon: number; acc: number }> => {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('Geolocation not supported by browser.'));
        return;
      }
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          resolve({
            lat: pos.coords.latitude,
            lon: pos.coords.longitude,
            acc: pos.coords.accuracy
          });
        },
        (err) => reject(err),
        { enableHighAccuracy: true, timeout: 10000 }
      );
    });
  };

  const handleSubmitAttendance = async (eventType: 'CHECK_IN' | 'CHECK_OUT') => {
    addLog(`Initiating ${eventType}...`);
    let coords;
    try {
      coords = await requestGPS();
      setLocation(coords);
      addLog(`Fetched GPS: Lat=${coords.lat.toFixed(4)}, Lon=${coords.lon.toFixed(4)}, Acc=${coords.acc.toFixed(1)}m`);
    } catch (err: any) {
      addLog(`Location error: ${err.message}`);
      return;
    }

    const payload = {
      event_type: eventType,
      client_timestamp: new Date().toISOString(),
      latitude: coords.lat,
      longitude: coords.lon,
      gps_accuracy: coords.acc,
      device_fingerprint: 'DEV-BROWSER-FINGERPRINT-MOCK-HASH',
      idempotency_key: `${eventType.toLowerCase()}-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      signature: 'CRYPTOGRAPHICALLY_SIGNED_SHA256_HASH_PLACEHOLDER'
    };

    if (offline) {
      addLog('No network connection detected. Writing payload to offline queue in IndexedDB.');
      await addToQueue({
        ...payload,
        sync_status: 'pending',
        retry_count: 0
      });
      addLog('Payload buffered successfully. Will auto-sync when online.');
    } else {
      try {
        const res = await axios.post(`${API_BASE_URL}/attendance/submit/`, payload, {
          headers: { Authorization: `Bearer ${token}` }
        });
        addLog(`Response: Status=${res.data.status}, Calculated Distance=${res.data.calculated_distance_meters}m`);
        if (res.data.notes) addLog(`Notes: ${res.data.notes}`);
        fetchHistory(token);
      } catch (err: any) {
        addLog(`Rejection: ${JSON.stringify(err.response?.data || err.message)}`);
      }
    }
  };

  const triggerManualSync = async () => {
    if (!token) {
      addLog('Must be logged in to sync offline queues.');
      return;
    }
    addLog('Triggering manual sync flush...');
    const synced = await flushOfflineQueue(token);
    addLog(`Synchronization complete. Synced ${synced} events.`);
    fetchHistory(token);
  };

  return (
    <div style={{ fontFamily: 'sans-serif', maxWidth: '600px', margin: '20px auto', padding: '15px', border: '1px solid #ccc', borderRadius: '8px' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '2px solid #1e3a8a', paddingBottom: '10px' }}>
        <h2 style={{ margin: 0, color: '#1e3a8a' }}>UPF Attendance Tracker</h2>
        <span style={{
          padding: '4px 8px',
          borderRadius: '4px',
          fontWeight: 'bold',
          backgroundColor: offline ? '#ef4444' : '#10b981',
          color: '#ffffff'
        }}>
          {offline ? 'OFFLINE' : 'ONLINE'}
        </span>
      </header>

      {!token ? (
        <form onSubmit={handleLogin} style={{ marginTop: '20px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <h3>Officer Portal Login</h3>
          <input
            type="text"
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px' }}
            required
          />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ padding: '8px', border: '1px solid #ccc', borderRadius: '4px' }}
            required
          />
          <button type="submit" style={{ padding: '10px', backgroundColor: '#1e3a8a', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' }}>
            Secure Log In
          </button>
        </form>
      ) : (
        <section style={{ marginTop: '20px' }}>
          <p>Logged in as: <strong>{username}</strong> ({userRole})</p>
          {activeStation && (
            <div style={{ backgroundColor: '#f3f4f6', padding: '10px', borderRadius: '4px', margin: '10px 0' }}>
              <p style={{ margin: '2px 0' }}><strong>Assigned Station:</strong> {activeStation.station_name}</p>
              <p style={{ margin: '2px 0' }}><strong>Service Number:</strong> {activeStation.service_number}</p>
              <p style={{ margin: '2px 0' }}><strong>Rank:</strong> {activeStation.rank}</p>
            </div>
          )}

          <div style={{ display: 'flex', gap: '10px', margin: '20px 0' }}>
            <button
              onClick={() => handleSubmitAttendance('CHECK_IN')}
              style={{ flex: 1, padding: '12px', backgroundColor: '#10b981', color: '#fff', border: 'none', borderRadius: '4px', fontWeight: 'bold', cursor: 'pointer' }}
            >
              Check In
            </button>
            <button
              onClick={() => handleSubmitAttendance('CHECK_OUT')}
              style={{ flex: 1, padding: '12px', backgroundColor: '#ef4444', color: '#fff', border: 'none', borderRadius: '4px', fontWeight: 'bold', cursor: 'pointer' }}
            >
              Check Out
            </button>
          </div>

          <button
            onClick={triggerManualSync}
            style={{ width: '100%', padding: '10px', backgroundColor: '#4b5563', color: '#fff', border: 'none', borderRadius: '4px', fontWeight: 'bold', cursor: 'pointer' }}
          >
            Force Queue Sync
          </button>

          <div style={{ marginTop: '25px' }}>
            <h3>Your Attendance Log (Daily Status)</h3>
            <ul style={{ paddingLeft: '20px' }}>
              {history.map((record) => (
                <li key={record.id} style={{ marginBottom: '8px' }}>
                  <strong>{record.date}</strong> - <span style={{
                    fontWeight: 'bold',
                    color: record.status === 'VERIFIED' ? '#10b981' : record.status === 'FLAGGED' ? '#f59e0b' : '#ef4444'
                  }}>{record.status}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <footer style={{ marginTop: '25px', borderTop: '1px solid #eee', paddingTop: '15px' }}>
        <h4>System Activity Log</h4>
        <div style={{
          maxHeight: '150px',
          overflowY: 'scroll',
          backgroundColor: '#1e293b',
          color: '#34d399',
          padding: '10px',
          borderRadius: '4px',
          fontSize: '12px',
          fontFamily: 'monospace'
        }}>
          {log.length === 0 ? <p style={{ margin: 0 }}>No actions logged yet.</p> : log.map((entry, index) => (
            <p key={index} style={{ margin: '2px 0' }}>{entry}</p>
          ))}
        </div>
      </footer>
    </div>
  );
}
