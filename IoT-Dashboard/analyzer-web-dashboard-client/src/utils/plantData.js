const API_BASE = process.env.REACT_APP_API_BASE_URL || 'http://localhost:5000/api';

export async function fetchDashboardData() {
  const endpoints = ['height', 'area', 'status', 'soil', 'temp', 'images', 'health'];
  const responses = await Promise.all(
    endpoints.map(async (endpoint) => {
      const response = await fetch(`${API_BASE}/${endpoint}`);
      if (!response.ok) {
        throw new Error(`Request for ${endpoint} failed with status ${response.status}`);
      }
      return response.json();
    })
  );

  return {
    height: responses[0],
    area: responses[1],
    status: responses[2],
    soil: responses[3],
    temperature: responses[4],
    images: responses[5],
    database: responses[6],
  };
}

export function getRecordText(record) {
  if (typeof record?.data === 'string') return record.data;
  if (typeof record?.line === 'string') return record.line;
  return '';
}

export function getPlantNumber(record) {
  if (Number.isInteger(record?.plant_id)) return record.plant_id;
  const match = getRecordText(record).match(/(?:^|\|)P(\d+)(?:\||$)/);
  return match ? Number(match[1]) : null;
}

export function getMetricValue(record, metric) {
  const directValue = Number(record?.value);
  if (Number.isFinite(directValue) && ['height', 'area'].includes(metric.toLowerCase())) {
    return directValue;
  }

  const field = getRecordText(record)
    .split('|')
    .find((part) => part.trim().toLowerCase().startsWith(`${metric.toLowerCase()}:`));
  if (!field) return null;

  const value = Number.parseFloat(field.slice(field.indexOf(':') + 1));
  return Number.isFinite(value) ? value : null;
}

export function getMeasurementValue(record) {
  return Number.isFinite(Number(record?.value)) ? Number(record.value) : null;
}

export function getMeasurementBaseline(record) {
  return Number.isFinite(Number(record?.baseline)) ? Number(record.baseline) : null;
}

export function getMeasurementGrowth(record) {
  return Number.isFinite(Number(record?.growth)) ? Number(record.growth) : null;
}

export function getPlantStatus(record) {
  const parts = getRecordText(record).split('|');
  const statusPart = parts.find((part) => part.trim().toLowerCase().startsWith('status:'));
  const status = statusPart?.slice(statusPart.indexOf(':') + 1).trim();
  const confidence = Number.parseFloat(parts[2]);

  return {
    label: status || 'Awaiting data',
    confidence: Number.isFinite(confidence) ? confidence : null,
  };
}

export function latestByPlant(records) {
  const latest = new Map();
  records.forEach((record) => {
    const plantNumber = getPlantNumber(record);
    if (!plantNumber) return;

    const current = latest.get(plantNumber);
    if (!current || new Date(record.timestamp) > new Date(current.timestamp)) {
      latest.set(plantNumber, record);
    }
  });
  return latest;
}

export function latestRecord(records) {
  return [...records].sort(
    (left, right) => new Date(right.timestamp) - new Date(left.timestamp)
  )[0] || null;
}

export function getEnvironmentValues(record) {
  const text = getRecordText(record);
  const temperature = text.match(/T-(-?\d+(?:\.\d+)?)/i);
  const humidity = text.match(/H-(-?\d+(?:\.\d+)?)/i);

  return {
    temperature: temperature ? Number.parseFloat(temperature[1]) : null,
    humidity: humidity ? Number.parseFloat(humidity[1]) : null,
  };
}

export function getStatusTone(label = '') {
  const value = label.toLowerCase();
  if (value === 'healthy') return 'healthy';
  if (value.includes('early blight')) return 'danger';
  if (value.includes('yellow leaf')) return 'warning';
  if (value.includes('powdery mildew')) return 'info';
  return 'neutral';
}

export function formatTimestamp(timestamp) {
  if (!timestamp) return 'No readings yet';
  const date = new Date(timestamp);
  return Number.isNaN(date.getTime())
    ? 'No readings yet'
    : date.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
}
