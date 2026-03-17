# AgentBuilder Frontend

React-based visual workflow designer for the AgentBuilder platform.

## Features

- **Drag-and-Drop Canvas**: Visual workflow design with React Flow
- **Node Palette**: Library of available node types organized by category
- **Property Inspector**: Configure node properties with dynamic forms
- **Real-time Validation**: Validate workflows before agent generation
- **Agent Generation**: Generate complete agents from visual workflows

## Getting Started

### Prerequisites
- Node.js 16+
- Backend API running at http://localhost:8000

### Installation

```bash
npm install
```

### Development

```bash
npm start
```

Or use the convenience script:

```bash
./start.sh
```

The app will be available at http://localhost:3000

### Build

```bash
npm run build
```

## Architecture

- **React + TypeScript**: Main framework
- **React Flow**: Canvas and node visualization
- **Zustand**: State management
- **Tailwind CSS**: Styling
- **Axios**: API client
- **React Hot Toast**: Notifications

## Usage

1. **Create Workflow**: Start with a new workflow or open existing
2. **Add Nodes**: Drag nodes from the palette to the canvas
3. **Configure Nodes**: Select nodes to edit their properties
4. **Connect Nodes**: Draw connections between node ports
5. **Validate**: Check workflow validity
6. **Test**: Run workflow in test mode
7. **Generate Agent**: Create deployable agent from workflow

## Node Types

- **Trigger**: HTTP endpoints, webhooks, schedules
- **Action**: API calls, code execution, database operations
- **Logic**: Conditionals, loops, error handling
- **Transform**: Data mapping, filtering, aggregation
- **Integration**: External service connectors
- **Output**: Response formatting, notifications