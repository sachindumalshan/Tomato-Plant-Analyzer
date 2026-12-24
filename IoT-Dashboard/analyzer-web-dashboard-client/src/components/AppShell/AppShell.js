import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faBars,
  faChartLine,
  faCircleInfo,
  faLeaf,
  faSeedling,
  faUsers,
  faXmark,
} from '@fortawesome/free-solid-svg-icons';
import Tomato from '../../assets/img/tomatologo.png';

const navigation = [
  { label: 'Overview', path: '/', icon: faChartLine, end: true },
  { label: 'Plant guide', path: '/plantdetail', icon: faLeaf },
  { label: 'Project', path: '/aboutproject', icon: faCircleInfo },
  { label: 'Research team', path: '/user', icon: faUsers },
];

function getPageTitle(pathname) {
  if (pathname.startsWith('/plants/')) return 'Plant details';
  return navigation.find(({ path }) => path === pathname)?.label || 'Plant details';
}

function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="app-shell">
      {menuOpen && (
        <button
          aria-label="Close navigation"
          className="sidebar-backdrop"
          onClick={() => setMenuOpen(false)}
          type="button"
        />
      )}
      <aside className={`app-sidebar${menuOpen ? ' is-open' : ''}`}>
        <Link className="brand-lockup" to="/" onClick={() => setMenuOpen(false)}>
          <span className="brand-mark"><img src={Tomato} alt="" /></span>
          <span className="brand-copy">
            <strong>TomatoLab</strong>
            <small>Smart growing research</small>
          </span>
        </Link>
        <button
          aria-label="Close menu"
          className="sidebar-close"
          onClick={() => setMenuOpen(false)}
          type="button"
        >
          <FontAwesomeIcon icon={faXmark} />
        </button>

        <div className="sidebar-section-label">Workspace</div>
        <nav aria-label="Main navigation" className="sidebar-navigation">
          {navigation.map(({ label, path, icon, end }) => (
            <NavLink
              className={({ isActive }) => `sidebar-link${isActive ? ' active' : ''}`}
              end={end}
              key={path}
              onClick={() => setMenuOpen(false)}
              to={path}
            >
              <FontAwesomeIcon icon={icon} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-grow-card">
          <span className="grow-icon"><FontAwesomeIcon icon={faSeedling} /></span>
          <strong>Growing with data</strong>
          <p>Track each seedling from one connected workspace.</p>
        </div>
        <div className="sidebar-footer">
          <span className="connection-dot" />
          Local greenhouse system
        </div>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <button
            aria-expanded={menuOpen}
            aria-label="Open navigation"
            className="mobile-menu-button"
            onClick={() => setMenuOpen(true)}
            type="button"
          >
            <FontAwesomeIcon icon={faBars} />
          </button>
          <div className="topbar-title">
            <span>Tomato plant research</span>
            <strong>{getPageTitle(location.pathname)}</strong>
          </div>
          <div className="topbar-status">
            <span className="connection-dot" />
            <span>Monitoring workspace</span>
          </div>
        </header>
        <main className="page-content" key={location.pathname}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default AppShell;
