import React from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faCamera,
  faChartLine,
  faCloudArrowUp,
  faMicrochip,
  faSeedling,
} from '@fortawesome/free-solid-svg-icons';

const workflow = [
  {
    number: '01',
    icon: faMicrochip,
    title: 'Sense the bed',
    text: 'Embedded sensors capture environmental conditions and plant-bed measurements.',
  },
  {
    number: '02',
    icon: faCamera,
    title: 'Observe each plant',
    text: 'Camera captures provide visual records to support plant-health analysis.',
  },
  {
    number: '03',
    icon: faCloudArrowUp,
    title: 'Store readings',
    text: 'Sensor and image records are sent to MongoDB for persistent research data.',
  },
  {
    number: '04',
    icon: faChartLine,
    title: 'Understand growth',
    text: 'The dashboard brings plant status, growth trends, and conditions together.',
  },
];

function AboutProject() {
  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <span className="eyebrow">Research overview</span>
          <h1>A smarter way to study seedlings</h1>
          <p>Connecting a physical tomato plant bed to useful, accessible growing data.</p>
        </div>
        <span className="heading-illustration"><FontAwesomeIcon icon={faSeedling} /></span>
      </section>

      <section className="project-hero">
        <div className="project-hero-copy">
          <span className="hero-kicker">IoT-based greenhouse research</span>
          <h2>Smart Plant Bed for Tomato Growth &amp; Health Monitoring</h2>
          <p>
            This project combines embedded sensing, image capture, and a web dashboard to
            observe tomato seedlings during the nursery stage. A nine-position plant bed
            provides a consistent place to compare plant development over time.
          </p>
          <div className="hero-tags">
            <span>9 plant positions</span><span>Sensor monitoring</span><span>Visual records</span>
          </div>
        </div>
        <div className="project-hero-art" aria-hidden="true">
          <div className="hero-sun" />
          <div className="hero-bed"><span /><span /><span /><span /><span /><span /><span /><span /><span /></div>
          <FontAwesomeIcon className="hero-leaf leaf-one" icon={faSeedling} />
          <FontAwesomeIcon className="hero-leaf leaf-two" icon={faSeedling} />
          <FontAwesomeIcon className="hero-leaf leaf-three" icon={faSeedling} />
        </div>
      </section>

      <section className="content-section">
        <div className="section-heading">
          <span className="eyebrow">From plant bed to dashboard</span>
          <h2>One connected research workflow</h2>
          <p>Each step contributes to a clearer picture of plant growth and health.</p>
        </div>
        <div className="workflow-grid">
          {workflow.map((step) => (
            <article className="workflow-card" key={step.number}>
              <div className="workflow-card-top">
                <span className="workflow-icon"><FontAwesomeIcon icon={step.icon} /></span>
                <span className="workflow-number">{step.number}</span>
              </div>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="research-note">
        <div className="research-note-icon"><FontAwesomeIcon icon={faSeedling} /></div>
        <div>
          <span className="eyebrow">Research focus</span>
          <h2>Observe before you intervene</h2>
          <p>
            Bringing growth measurements, environmental readings, health classifications,
            and camera observations into one place helps researchers review changes and
            identify when a plant may need attention. Sensor readings should be interpreted
            alongside direct observation and the conditions of each experiment.
          </p>
        </div>
      </section>
    </div>
  );
}

export default AboutProject;
