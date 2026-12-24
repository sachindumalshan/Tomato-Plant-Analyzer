import React from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faEnvelope, faFlask } from '@fortawesome/free-solid-svg-icons';
import UserOne from '../assets/img/sachindu_malshan.jpg';
import UserTwo from '../assets/img/denuwan_yashodana.jpg';

const members = [
  {
    name: 'Sachindu Malshan',
    email: 'cst19035@std.uwu.ac.lk',
    image: UserOne,
    initials: 'SM',
    focus: 'Collaborative research project',
  },
  {
    name: 'Denuwan Yashodana',
    email: 'cst19031@std.uwu.ac.lk',
    image: UserTwo,
    initials: 'DY',
    focus: 'Collaborative research project',
  },
];

function User() {
  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <span className="eyebrow">People behind the project</span>
          <h1>Research team</h1>
          <p>A collaborative project bringing plant science and connected systems together.</p>
        </div>
        <span className="heading-illustration"><FontAwesomeIcon icon={faFlask} /></span>
      </section>

      <section className="team-intro panel">
        <div className="team-intro-mark"><FontAwesomeIcon icon={faFlask} /></div>
        <div>
          <span className="eyebrow">Student research project</span>
          <h2>Built through collaboration</h2>
          <p>
            The team develops the plant-bed monitoring experience from embedded data
            collection through storage, analysis, and dashboard presentation.
          </p>
        </div>
      </section>

      <section aria-label="Project group members" className="team-grid">
        {members.map((member) => (
          <article className="member-card" key={member.email}>
            <div className="member-photo-wrap">
              <img alt={member.name} className="member-photo" src={member.image} />
              <span className="member-initials">{member.initials}</span>
            </div>
            <div className="member-content">
              <span className="eyebrow">Project member</span>
              <h2>{member.name}</h2>
              <p className="member-focus">{member.focus}</p>
              <a className="member-email" href={`mailto:${member.email}`}>
                <FontAwesomeIcon icon={faEnvelope} />
                {member.email}
              </a>
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}

export default User;
