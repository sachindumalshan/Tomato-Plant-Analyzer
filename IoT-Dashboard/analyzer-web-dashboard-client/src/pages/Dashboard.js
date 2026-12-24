import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faArrowRight,
  faDroplet,
  faLeaf,
  faTemperatureHalf,
} from '@fortawesome/free-solid-svg-icons';
import useDashboardData from '../hooks/useDashboardData';
import {
  formatTimestamp,
  getEnvironmentValues,
  getMetricValue,
  getPlantStatus,
  getStatusTone,
  latestByPlant,
  latestRecord,
} from '../utils/plantData';

const plantNumbers = Array.from({ length: 9 }, (_, index) => index + 1);
const activePlantNumbers = plantNumbers.slice(0, 3);

function Dashboard() {
  const { data, loading, error, lastUpdated, refresh } = useDashboardData();
  const latestStatus = useMemo(() => latestByPlant(data.status), [data.status]);
  const latestSoil = useMemo(() => latestByPlant(data.soil), [data.soil]);
  const activeStatuses = useMemo(
    () => new Map(activePlantNumbers
      .filter((plantNumber) => latestStatus.has(plantNumber))
      .map((plantNumber) => [plantNumber, latestStatus.get(plantNumber)])),
    [latestStatus]
  );
  const latestTemperature = latestRecord(data.temperature);
  const environment = latestTemperature ? getEnvironmentValues(latestTemperature) : {};
  const healthCounts = useMemo(() => {
    const counts = { healthy: 0, attention: 0, unknown: 0 };
    activeStatuses.forEach((record) => {
      const label = getPlantStatus(record).label;
      if (label === 'Awaiting data') counts.unknown += 1;
      else if (getStatusTone(label) === 'healthy') counts.healthy += 1;
      else counts.attention += 1;
    });
    counts.unknown += activePlantNumbers.length - activeStatuses.size;
    return counts;
  }, [activeStatuses]);
  const reportingPlants = activeStatuses.size;
  const donutTotal = healthCounts.healthy + healthCounts.attention;
  const healthyAngle = donutTotal ? (healthCounts.healthy / donutTotal) * 360 : 0;
  const donutStyle = {
    background: donutTotal
      ? `conic-gradient(#2c8a55 0deg ${healthyAngle}deg, #edaa54 ${healthyAngle}deg 360deg)`
      : '#e8eeea',
  };

  return (
    <div className="page-stack">
      <section className="page-heading overview-heading">
        <div>
          <span className="eyebrow">Greenhouse · nursery stage</span>
          <h1>Your plant bed, at a glance</h1>
          <p>Live sensor readings and health signals from the three plants in this development phase.</p>
        </div>
        <button className="button button-secondary refresh-button" onClick={refresh} type="button">
          <span className="refresh-glyph" aria-hidden="true">↻</span>
          Refresh readings
        </button>
      </section>

      {error && <div className="notice notice-error" role="alert">{error}</div>}

      <section aria-label="Greenhouse summary" className="summary-grid">
        <article className="summary-card">
          <span className="summary-icon icon-green"><FontAwesomeIcon icon={faLeaf} /></span>
          <div className="summary-copy">
            <span>Active plants</span>
            <strong>03 <small>of 09</small></strong>
            <em>Six positions reserved</em>
          </div>
        </article>
        <article className="summary-card">
          <span className="summary-icon icon-blue"><FontAwesomeIcon icon={faTemperatureHalf} /></span>
          <div className="summary-copy">
            <span>Air temperature</span>
            <strong>{environment.temperature ?? '—'}<small>°C</small></strong>
            <em>{formatTimestamp(latestTemperature?.timestamp)}</em>
          </div>
        </article>
        <article className="summary-card">
          <span className="summary-icon icon-violet"><FontAwesomeIcon icon={faDroplet} /></span>
          <div className="summary-copy">
            <span>Air humidity</span>
            <strong>{environment.humidity ?? '—'}<small>%</small></strong>
            <em>Latest environment reading</em>
          </div>
        </article>
        <article className="summary-card">
          <span className="summary-icon icon-amber"><FontAwesomeIcon icon={faLeaf} /></span>
          <div className="summary-copy">
            <span>Plants reporting</span>
            <strong>{String(reportingPlants).padStart(2, '0')}<small> / 03</small></strong>
            <em>{healthCounts.healthy} currently healthy</em>
          </div>
        </article>
      </section>

      <div className="dashboard-columns">
        <section className="panel health-panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Plant health</span>
              <h2>Bed condition</h2>
            </div>
            <span className={`database-pill ${data.database?.status === 'connected' ? 'is-connected' : ''}`}>
              <span className="connection-dot" />
              {data.database?.status === 'connected' ? 'Database live' : 'Connecting'}
            </span>
          </div>
          <div className="health-overview">
            <div className="health-donut" style={donutStyle}>
              <div className="health-donut-center">
                <strong>{healthCounts.healthy}</strong>
                <span>healthy</span>
              </div>
            </div>
            <div className="health-legend">
              <div><span className="legend-dot healthy" /><span>Healthy</span><strong>{healthCounts.healthy}</strong></div>
              <div><span className="legend-dot attention" /><span>Needs attention</span><strong>{healthCounts.attention}</strong></div>
              <div><span className="legend-dot unknown" /><span>Awaiting data</span><strong>{healthCounts.unknown}</strong></div>
            </div>
          </div>
          <div className="health-note">
            Health labels are based on the latest plant-status records received from the analyzer.
          </div>
          <div className="panel-footnote">
            Last dashboard sync: {lastUpdated ? lastUpdated.toLocaleTimeString() : 'Loading'}
          </div>
        </section>

        <section className="panel bed-panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Growing bed</span>
              <h2>Plant positions <span className="heading-count">03 active</span></h2>
            </div>
            <span className="bed-layout-label">3 × 3 layout</span>
          </div>
          <div aria-label="Nine plants in a three by three bed" className="plant-grid">
            {plantNumbers.map((plantNumber) => {
              const isActive = activePlantNumbers.includes(plantNumber);
              const statusRecord = isActive ? latestStatus.get(plantNumber) : null;
              const status = statusRecord ? getPlantStatus(statusRecord) : { label: 'Awaiting data' };
              const soil = isActive ? latestSoil.get(plantNumber) : null;
              const soilValue = soil ? getMetricValue(soil, 'Soil') : null;
              const tone = isActive ? getStatusTone(status.label) : 'neutral';
              const tileContent = (
                <>
                  <div className="plant-tile-top">
                    <span className="plant-number">P{String(plantNumber).padStart(2, '0')}</span>
                    <span aria-label={isActive ? status.label : 'Coming soon'} className={`status-dot ${tone}`} />
                  </div>
                  <FontAwesomeIcon className="plant-tile-leaf" icon={faLeaf} />
                  <span className="plant-health-label">{isActive ? status.label : 'Coming soon'}</span>
                  <span className="plant-soil-label">
                    {!isActive ? 'Not active yet' : soilValue === null ? 'Soil —' : `Soil ${soilValue}%`}
                  </span>
                  {isActive && <span className="plant-tile-arrow"><FontAwesomeIcon icon={faArrowRight} /></span>}
                </>
              );

              return isActive ? (
                <Link
                  aria-label={`Open plant ${plantNumber} details, ${status.label}`}
                  className={`plant-tile tone-${tone}`}
                  key={plantNumber}
                  to={`/plants/${plantNumber}`}
                >
                  {tileContent}
                </Link>
              ) : (
                <button
                  aria-label={`Plant ${plantNumber}, coming soon`}
                  className="plant-tile plant-tile-disabled"
                  disabled
                  key={plantNumber}
                  type="button"
                >
                  {tileContent}
                </button>
              );
            })}
          </div>
          {loading && <div className="panel-footnote">Loading the latest plant records…</div>}
          <div className="bed-caption">
            Select Plants 1–3 to explore their growth and sensor history. Positions 4–9 are reserved for later.
          </div>
        </section>
      </div>
    </div>
  );
}

export default Dashboard;
