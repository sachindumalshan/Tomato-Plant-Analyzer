import React from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faBug,
  faDroplet,
  faLeaf,
  faSeedling,
  faSun,
} from '@fortawesome/free-solid-svg-icons';
import TomatoOne from '../assets/img/young-tomato-plant-1.jpg';
import TomatoTwo from '../assets/img/young-tomato-plant-2.jpg';
import TomatoThree from '../assets/img/young-tomato-plant-3.jpg';
import TomatoFour from '../assets/img/young-tomato-plant-4.jpg';
import TomatoFive from '../assets/img/young-tomato-plant-5.jpg';

const stages = [
  {
    title: 'Germination',
    timing: 'About 5–10 days',
    image: TomatoOne,
    icon: faSeedling,
    text: 'Seeds begin to sprout in a warm, evenly moist growing medium.',
  },
  {
    title: 'Seedling growth',
    timing: 'First few weeks',
    image: TomatoTwo,
    icon: faSun,
    text: 'Young plants develop true leaves and benefit from steady light and careful watering.',
  },
  {
    title: 'Vegetative growth',
    timing: 'Ongoing development',
    image: TomatoThree,
    icon: faLeaf,
    text: 'Leaves and stems expand as the plant builds the structure needed for later growth.',
  },
  {
    title: 'Hardening & transplant',
    timing: 'Before moving outdoors',
    image: TomatoFour,
    icon: faSun,
    text: 'Gradual exposure to outdoor conditions can help prepare seedlings for transplanting.',
  },
  {
    title: 'Monitor plant health',
    timing: 'Throughout the nursery stage',
    image: TomatoFive,
    icon: faDroplet,
    text: 'Review moisture, growth, visual changes, and disease indicators together.',
  },
];

const issues = [
  {
    title: 'Early blight',
    text: 'Often appears as dark, target-like leaf spots. Remove affected material and monitor humidity and airflow.',
    tone: 'danger',
  },
  {
    title: 'Yellow leaf curl',
    text: 'Leaf curling and yellowing can have several causes. Check new growth and review environmental conditions.',
    tone: 'warning',
  },
  {
    title: 'Powdery mildew',
    text: 'A pale, powder-like coating may appear on leaves. Inspect plants regularly and improve air circulation.',
    tone: 'info',
  },
];

function PlantDetail() {
  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <span className="eyebrow">Growing reference</span>
          <h1>Tomato plant guide</h1>
          <p>Nursery-stage milestones and observations to keep in mind while reviewing live data.</p>
        </div>
        <span className="heading-illustration"><FontAwesomeIcon icon={faLeaf} /></span>
      </section>

      <section className="guide-callout">
        <div className="guide-callout-icon"><FontAwesomeIcon icon={faSeedling} /></div>
        <div>
          <h2>Healthy growth is a pattern, not a single reading.</h2>
          <p>Use the dashboard’s sensor history alongside camera observations and your experiment notes.</p>
        </div>
      </section>

      <section className="content-section">
        <div className="section-heading">
          <span className="eyebrow">Development</span>
          <h2>From seed to strong seedling</h2>
          <p>Timing varies by variety and growing conditions; treat these stages as a general guide.</p>
        </div>
        <div className="stage-grid">
          {stages.map((stage, index) => (
            <article className="stage-card" key={stage.title}>
              <div className="stage-image-wrap">
                <img alt={stage.title} className="stage-image" src={stage.image} />
                <span className="stage-index">{String(index + 1).padStart(2, '0')}</span>
              </div>
              <div className="stage-content">
                <span className="stage-icon"><FontAwesomeIcon icon={stage.icon} /></span>
                <span className="stage-timing">{stage.timing}</span>
                <h3>{stage.title}</h3>
                <p>{stage.text}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="content-section">
        <div className="section-heading">
          <span className="eyebrow">Plant health</span>
          <h2>Signals worth investigating</h2>
          <p>Automated labels are indicators for review, not a substitute for diagnosis.</p>
        </div>
        <div className="issue-grid">
          {issues.map((issue) => (
            <article className={`issue-card issue-${issue.tone}`} key={issue.title}>
              <div className="issue-icon"><FontAwesomeIcon icon={faBug} /></div>
              <h3>{issue.title}</h3>
              <p>{issue.text}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

export default PlantDetail;
