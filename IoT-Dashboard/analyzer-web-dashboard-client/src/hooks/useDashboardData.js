import { useCallback, useEffect, useState } from 'react';
import { fetchDashboardData } from '../utils/plantData';

const emptyData = {
  height: [],
  area: [],
  status: [],
  soil: [],
  temperature: [],
  images: [],
  database: null,
};

export default function useDashboardData() {
  const [data, setData] = useState(emptyData);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [lastUpdated, setLastUpdated] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const nextData = await fetchDashboardData();
      setData(nextData);
      setError('');
      setLastUpdated(new Date());
    } catch (requestError) {
      console.error('Unable to load greenhouse readings:', requestError);
      setError('Could not load live readings. Check the backend and database connection.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const intervalId = window.setInterval(refresh, 30000);
    return () => window.clearInterval(intervalId);
  }, [refresh]);

  return { data, loading, error, lastUpdated, refresh };
}
