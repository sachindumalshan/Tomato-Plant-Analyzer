import {
  getEnvironmentValues,
  getMeasurementBaseline,
  getMeasurementGrowth,
  getMeasurementValue,
  getMetricValue,
  getPlantNumber,
  getPlantStatus,
  getStatusTone,
  latestByPlant,
} from './plantData';

describe('plant data parsing', () => {
  test('parses plant metrics and classifications from stored sensor payloads', () => {
    const record = {
      data: 'P4|Status:Early Blight|71%',
      timestamp: '2026-11-25T10:00:00.000Z',
    };

    expect(getPlantNumber(record)).toBe(4);
    expect(getPlantStatus(record)).toEqual({ label: 'Early Blight', confidence: 71 });
    expect(getStatusTone(getPlantStatus(record).label)).toBe('danger');
    expect(getMetricValue({ data: 'P4|Height: 12.6' }, 'Height')).toBe(12.6);
    expect(getPlantNumber({ plant_id: 7 })).toBe(7);
  });

  test('accepts legacy line records and parses environmental readings', () => {
    expect(getPlantNumber({ line: 'P2|Soil: 54.0' })).toBe(2);
    expect(getEnvironmentValues({ data: 'T-23.4|H-67.0' })).toEqual({
      temperature: 23.4,
      humidity: 67,
    });
    expect(getMetricValue({ data: 'P2|Soil: unavailable' }, 'Soil')).toBeNull();
    expect(getMeasurementValue({ value: 35000 })).toBe(35000);
    expect(getMeasurementBaseline({ baseline: 33000 })).toBe(33000);
    expect(getMeasurementGrowth({ growth: 5000 })).toBe(5000);
  });

  test('keeps only the latest record per plant', () => {
    const latest = latestByPlant([
      { data: 'P1|Status:Healthy|90%', timestamp: '2026-11-24T10:00:00.000Z' },
      { data: 'P1|Status:Healthy|96%', timestamp: '2026-11-25T10:00:00.000Z' },
      { data: 'P3|Status:Early Blight|70%', timestamp: '2026-11-25T09:00:00.000Z' },
    ]);

    expect(latest.size).toBe(2);
    expect(getPlantStatus(latest.get(1)).confidence).toBe(96);
    expect(getPlantNumber({ data: 'environment|T-22.0|H-65.0' })).toBeNull();
  });
});
