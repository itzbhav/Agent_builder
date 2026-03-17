
import React, { useState, useEffect } from 'react';

export const DatabaseSetupWizard = ({ onComplete }) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [config, setConfig] = useState({});
  const [wizardData, setWizardData] = useState(null);

  useEffect(() => {
    // Load wizard configuration
    fetch('/api/database/wizard-config')
      .then(res => res.json())
      .then(data => setWizardData(data));
  }, []);

  const handleNext = async () => {
    if (currentStep === wizardData.steps.length - 1) {
      // Complete setup
      const response = await fetch('/api/database/setup-schema', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        onComplete(config);
      }
    } else {
      setCurrentStep(currentStep + 1);
    }
  };

  return (
    <div className="database-wizard">
      <h2>Database Setup Wizard</h2>
      {wizardData && (
        <WizardStep 
          step={wizardData.steps[currentStep]}
          config={config}
          onChange={setConfig}
          onNext={handleNext}
        />
      )}
    </div>
  );
};

export const DatabaseHealthDashboard = () => {
  const [health, setHealth] = useState(null);
  
  useEffect(() => {
    const checkHealth = () => {
      fetch('/api/database/health')
        .then(res => res.json())
        .then(setHealth);
    };
    
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="database-health">
      <h3>Database Status</h3>
      {health && (
        <div className="health-metrics">
          <div className={`status ${health.connection_status}`}>
            {health.connection_status}
          </div>
          <div className="metric">
            <span>Total Conversations:</span>
            <span>{health.total_conversations}</span>
          </div>
        </div>
      )}
    </div>
  );
};
