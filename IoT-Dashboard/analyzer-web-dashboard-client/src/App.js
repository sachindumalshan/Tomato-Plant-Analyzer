import React from 'react';
import './App.css';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './components/AppShell/AppShell';
import Dashboard from './pages/Dashboard';
import PlantDetail from './pages/PlantDetail';
import PlantProfile from './pages/PlantProfile';
import User from './pages/User';
import AboutProject from './pages/AboutProject';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<Dashboard />} />
          <Route path="/plantdetail" element={<PlantDetail />} />
          <Route path="/plants/:plantNumber" element={<PlantProfile />} />
          <Route path="/user" element={<User />} />
          <Route path="/aboutproject" element={<AboutProject />} />
          {['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'].map(
            (name, index) => (
              <Route
                element={<Navigate replace to={`/plants/${index + 1}`} />}
                key={name}
                path={`/plant${name}`}
              />
            )
          )}
          <Route path="*" element={<Navigate replace to="/" />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
