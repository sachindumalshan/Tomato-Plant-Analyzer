import { render, screen } from '@testing-library/react';
import App from './App';

describe('dashboard application', () => {
  beforeEach(() => {
    jest.spyOn(global, 'fetch').mockImplementation((url) => {
      let data = [];
      if (url.endsWith('/health')) {
        data = { status: 'connected', database: 'tomato_analyzer' };
      } else if (url.endsWith('/status')) {
        data = [{ _id: 'status-1', data: 'P1|Status:Healthy|96%', timestamp: new Date().toISOString() }];
      } else if (url.endsWith('/temp')) {
        data = [{ _id: 'temp-1', data: 'T-23.4|H-67.0', timestamp: new Date().toISOString() }];
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve(data) });
    });
  });

  afterEach(() => {
    global.fetch.mockRestore();
  });

  test('keeps three plants active and leaves six positions visible but disabled', async () => {
    const { unmount } = render(<App />);

    expect(await screen.findByRole('heading', { name: /your plant bed, at a glance/i })).toBeInTheDocument();
    expect(await screen.findByText('23.4')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open plant 1 details, healthy/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /open plant 3 details, awaiting data/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /open plant 4 details/i })).not.toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /coming soon/i })).toHaveLength(6);
    expect(screen.getByText('03', { selector: '.summary-card strong' })).toBeInTheDocument();
    unmount();
  });
});
