import React from 'react';
import { render, screen } from '@testing-library/react';
import App from './App';

// Mock the API calls
jest.mock('./services/api', () => ({
  nodeApi: {
    getAllNodes: jest.fn().mockResolvedValue({
      categories: {
        trigger: [],
        action: [],
        logic: [],
        transform: [],
        integration: [],
        output: []
      }
    })
  }
}));

test('renders AgentBuilder title', () => {
  render(<App />);
  const titleElement = screen.getByText(/AgentBuilder/i);
  expect(titleElement).toBeInTheDocument();
});