import React, { useMemo } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faArrowLeft,
  faDroplet,
  faLeaf,
  faRulerVertical,
  faSeedling,
} from '@fortawesome/free-solid-svg-icons';
import SensorTrend from '../components/SensorTrend/SensorTrend';
import useDashboardData from '../hooks/useDashboardData';
import {
  formatTimestamp,
  getMeasurementBaseline,
  getMeasurementGrowth,
  getMeasurementValue,
  getMetricValue,
  getPlantNumber,
  getPlantStatus,
  getStatusTone,
  latestByPlant,
} from '../utils/plantData';

function PlantProfile() {
  const { plantNumber: plantNumberParam } = useParams();
  const plantNumber = Number(plantNumberParam);
  const { data, loading, error } = useDashboardData();

  const plantRecords = useMemo(() => ({
    height: data.height.filter((record) => getPlantNumber(record) === plantNumber),
    area: data.area.filter((record) => getPlantNumber(record) === plantNumber),
    soil: data.soil.filter((record) => getPlantNumber(record) === plantNumber),
    status: data.status.filter((record) => getPlantNumber(record) === plantNumber),
    images: data.images.filter((record) =>
      new RegExp(`^(?:image|plant)_0?${plantNumber}\\.(jpg|jpeg|png)$`, 'i').test(record.filename || '')
    ),
  }), [data, plantNumber]);

  const latestStatus = latestByPlant(plantRecords.status).get(plantNumber);
  const status = latestStatus ? getPlantStatus(latestStatus) : { label: 'Awaiting data' };
  const latestFor = (records) => [...records].sort(
    (left, right) => new Date(right.timestamp) - new Date(left.timestamp)
  )[0];
  const firstFor = (records) => [...records].sort(
    (left, right) => new Date(left.timestamp) - new Date(right.timestamp)
  )[0];
  const height = latestFor(plantRecords.height);
  const area = latestFor(plantRecords.area);
  const firstHeight = firstFor(plantRecords.height);
  const firstArea = firstFor(plantRecords.area);
  const soil = latestFor(plantRecords.soil);
  const statusHistory = [...plantRecords.status]
    .sort((left, right) => new Date(right.timestamp) - new Date(left.timestamp))
    .slice(0, 8);

  const trendPoints = (records, metric) => {
    const sorted = [...records].sort((left, right) => new Date(left.timestamp) - new Date(right.timestamp));
    if (sorted.length === 0) return [];

    const baselineRecord = sorted[0];
    const baseline = getMeasurementBaseline(baselineRecord) ?? getMeasurementValue(baselineRecord) ?? getMetricValue(baselineRecord, metric);

    return sorted
      .map((record) => {
        const growth = getMeasurementGrowth(record);
        if (growth !== null) {
          return { timestamp: record.timestamp, value: growth };
        }

        const current = getMeasurementValue(record) ?? getMetricValue(record, metric);
        return {
          timestamp: record.timestamp,
          value: baseline === null || current === null ? null : current - baseline,
        };
      })
      .filter((point) => point.value !== null);
  };

  const heightPoints = trendPoints(plantRecords.height, 'Height');
  const areaPoints = trendPoints(plantRecords.area, 'Area');
  const soilPoints = trendPoints(plantRecords.soil, 'Soil');
  const currentHeightValue = height ? (getMeasurementValue(height) ?? getMetricValue(height, 'Height')) : null;
  const currentAreaValue = area ? (getMeasurementValue(area) ?? getMetricValue(area, 'Area')) : null;
  const baselineHeightValue = firstHeight ? (getMeasurementBaseline(firstHeight) ?? getMeasurementValue(firstHeight) ?? getMetricValue(firstHeight, 'Height')) : null;
  const baselineAreaValue = firstArea ? (getMeasurementBaseline(firstArea) ?? getMeasurementValue(firstArea) ?? getMetricValue(firstArea, 'Area')) : null;
  const heightGrowth = height ? (getMeasurementGrowth(height) ?? (currentHeightValue === null || baselineHeightValue === null ? null : currentHeightValue - baselineHeightValue)) : null;
  const areaGrowth = area ? (getMeasurementGrowth(area) ?? (currentAreaValue === null || baselineAreaValue === null ? null : currentAreaValue - baselineAreaValue)) : null;
  const firstHeightValue = baselineHeightValue;
  const firstAreaValue = baselineAreaValue;

  if (!Number.isInteger(plantNumber) || plantNumber < 1 || plantNumber > 9) {
    return <Navigate replace to="/" />;
  }

  return (
    <div className="page-stack">
      <Link className="back-link" to="/">
        <FontAwesomeIcon icon={faArrowLeft} /> Back to plant bed
      </Link>

      <section className="plant-profile-hero">
        <div className="profile-plant-mark"><FontAwesomeIcon icon={faSeedling} /></div>
        <div className="profile-hero-copy">
          <span className="eyebrow">Growing bed · position {String(plantNumber).padStart(2, '0')}</span>
          <h1>Plant {plantNumber}</h1>
          <p>Growth measurements, health classification, and visual records for this plant.</p>
        </div>
        <div className={`profile-status status-${getStatusTone(status.label)}`}>
          <span className={`status-dot ${getStatusTone(status.label)}`} />
          <div><small>Latest status</small><strong>{status.label}</strong></div>
        </div>
      </section>

      {error && <div className="notice notice-error" role="alert">{error}</div>}

        <section aria-label={`Plant ${plantNumber} latest measurements`} className="detail-metric-grid">
          <article className="detail-metric-card">
            <span className="summary-icon icon-green"><FontAwesomeIcon icon={faRulerVertical} /></span>
            <div>
              <span>Plant height</span>
              <strong>{height ? getMeasurementValue(height) ?? getMetricValue(height, 'Height') : '—'} <small>cm</small></strong>
              <em>
                {firstHeightValue === null || heightGrowth === null
                  ? formatTimestamp(height?.timestamp)
                  : `First ${firstHeightValue.toFixed(1)} cm · +${heightGrowth.toFixed(1)} cm from baseline`}
              </em>
            </div>
          </article>
          <article className="detail-metric-card">
            <span className="summary-icon icon-blue"><FontAwesomeIcon icon={faLeaf} /></span>
            <div>
              <span>Relative leaf area</span>
              <strong>{area ? getMeasurementValue(area) ?? getMetricValue(area, 'Area') : '—'} <small>px</small></strong>
              <em>
                {firstAreaValue === null || areaGrowth === null
                  ? formatTimestamp(area?.timestamp)
                  : `First ${firstAreaValue.toFixed(1)} px · +${areaGrowth.toFixed(1)} px from baseline`}
              </em>
            </div>
          </article>
        <article className="detail-metric-card">
          <span className="summary-icon icon-violet"><FontAwesomeIcon icon={faDroplet} /></span>
          <div><span>Soil moisture</span><strong>{soil ? getMetricValue(soil, 'Soil') : '—'} <small>%</small></strong><em>{formatTimestamp(soil?.timestamp)}</em></div>
        </article>
        <article className="detail-metric-card status-metric">
          <span className={`summary-icon tone-icon-${getStatusTone(status.label)}`}><FontAwesomeIcon icon={faSeedling} /></span>
          <div><span>Health confidence</span><strong>{status.confidence ?? '—'} <small>{status.confidence === null ? '' : '%'}</small></strong><em>{formatTimestamp(latestStatus?.timestamp)}</em></div>
        </article>
      </section>

      <section className="content-section">
        <div className="section-heading">
          <span className="eyebrow">Growth history</span>
          <h2>Relative growth over time</h2>
          <p>Each line starts from the first stored reading for this plant and shows how far it has grown since then.</p>
        </div>
        <div className="trend-grid">
          <SensorTrend color="#328c59" points={heightPoints} title="Plant height growth" unit="cm" />
          <SensorTrend color="#5985cc" points={areaPoints} title="Leaf area growth" unit="px" />
          <SensorTrend color="#8c70c7" points={soilPoints} title="Soil moisture" unit="%" />
        </div>
      </section>

      <div className="profile-lower-grid">
        <section className="panel history-panel">
          <div className="panel-heading">
            <div><span className="eyebrow">Latest records</span><h2>Health history</h2></div>
            <span className="table-count">{statusHistory.length} records</span>
          </div>
          {statusHistory.length > 0 ? (
            <div className="table-scroll">
              <table className="data-table">
                <thead><tr><th>Date</th><th>Classification</th><th>Confidence</th></tr></thead>
                <tbody>
                  {statusHistory.map((record) => {
                    const reading = getPlantStatus(record);
                    return (
                      <tr key={record._id || `${record.timestamp}-${reading.label}`}>
                        <td>{formatTimestamp(record.timestamp)}</td>
                        <td><span className={`health-badge tone-${getStatusTone(reading.label)}`}>{reading.label}</span></td>
                        <td>{reading.confidence === null ? '—' : `${reading.confidence}%`}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-state compact-empty"><FontAwesomeIcon icon={faSeedling} /><p>No health readings recorded for this plant yet.</p></div>
          )}
        </section>

        <section className="panel gallery-panel">
          <div className="panel-heading">
            <div><span className="eyebrow">Camera records</span><h2>Plant images</h2></div>
            <span className="table-count">{plantRecords.images.length} images</span>
          </div>
          {plantRecords.images.length > 0 ? (
            <div className="image-gallery">
              {plantRecords.images.map((image) => {
                const imageType = image.filename?.toLowerCase().endsWith('.png')
                  ? 'image/png'
                  : 'image/jpeg';
                const source = image.image_data?.startsWith('data:')
                  ? image.image_data
                  : `data:${imageType};base64,${image.image_data || ''}`;
                return (
                  <figure key={image._id || image.filename}>
                    <img alt={`Plant ${plantNumber} captured ${formatTimestamp(image.timestamp)}`} src={source} />
                    <figcaption>{formatTimestamp(image.timestamp)}</figcaption>
                  </figure>
                );
              })}
            </div>
          ) : (
            <div className="empty-state compact-empty"><FontAwesomeIcon icon={faLeaf} /><p>No camera images received for this plant yet.</p></div>
          )}
        </section>
      </div>

      <div className="profile-pager">
        {plantNumber > 1 ? <Link className="button button-secondary" to={`/plants/${plantNumber - 1}`}>← Plant {plantNumber - 1}</Link> : <span />}
        <span>{loading ? 'Updating readings…' : `Position ${plantNumber} of 9`}</span>
        {plantNumber < 9 ? <Link className="button button-secondary" to={`/plants/${plantNumber + 1}`}>Plant {plantNumber + 1} →</Link> : <span />}
      </div>
    </div>
  );
}

export default PlantProfile;
