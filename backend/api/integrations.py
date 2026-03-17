"""
Integration Configuration API
=============================
API endpoints for managing integration configurations dynamically.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import json
from pathlib import Path

from core.integration_manager import get_integration_manager

router = APIRouter(prefix="/api/integrations", tags=["integrations"])


class IntegrationConfigRequest(BaseModel):
    """Request model for creating/updating integration configuration"""
    config_name: str
    credentials: Dict[str, Any]
    is_default: bool = False
    enabled: bool = True


class IntegrationConfigUpdateRequest(BaseModel):
    """Request model for updating integration configuration"""
    credentials: Optional[Dict[str, Any]] = None
    is_default: Optional[bool] = None
    enabled: Optional[bool] = None


class IntegrationTestRequest(BaseModel):
    """Request model for testing integration credentials"""
    credentials: Dict[str, Any]


@router.get("/")
async def list_integrations():
    """
    List all discovered integrations and their configurations.
    Returns metadata about each integration including credential requirements.
    """
    manager = get_integration_manager()
    
    # Rediscover integrations in case new ones were added
    manager.discover_integrations()
    
    integrations = manager.list_integrations()
    
    return {
        "success": True,
        "integrations": integrations,
        "total": len(integrations)
    }


@router.get("/{integration_id}")
async def get_integration(integration_id: str):
    """
    Get detailed information about a specific integration.
    """
    manager = get_integration_manager()
    
    metadata = manager.get_integration_metadata(integration_id)
    if not metadata:
        raise HTTPException(status_code=404, detail=f"Integration '{integration_id}' not found")
    
    configurations = manager.get_configurations(integration_id)
    
    return {
        "success": True,
        "integration": {
            "id": integration_id,
            "name": metadata['name'],
            "description": metadata['description'],
            "icon": metadata['icon'],
            "credential_fields": metadata['credential_fields'],
            "configurations": [
                {
                    "name": config.config_name,
                    "enabled": config.enabled,
                    "is_default": config.is_default,
                    "created_at": config.created_at,
                    "updated_at": config.updated_at,
                    # Don't send actual credentials to frontend
                    "has_credentials": bool(config.credentials)
                }
                for config in configurations
            ]
        }
    }


@router.get("/{integration_id}/configurations")
async def list_configurations(integration_id: str):
    """
    List all configurations for a specific integration.
    """
    manager = get_integration_manager()
    
    configurations = manager.get_configurations(integration_id)
    
    return {
        "success": True,
        "configurations": [
            {
                "name": config.config_name,
                "enabled": config.enabled,
                "is_default": config.is_default,
                "created_at": config.created_at,
                "updated_at": config.updated_at
            }
            for config in configurations
        ],
        "total": len(configurations)
    }


@router.get("/{integration_id}/available-configs")
async def get_available_configs_for_node(integration_id: str):
    """
    Get available configurations for use in node property inspector.
    Returns options suitable for dropdown selection in the UI.
    """
    manager = get_integration_manager()
    
    # Get all configurations for this integration
    configurations = manager.get_configurations(integration_id)
    enabled_configs = [c for c in configurations if c.enabled]
    
    # Build options for the dropdown
    options = []
    
    # Always include manual option
    options.append({
        "value": "__manual__",
        "label": "Manual Configuration",
        "description": "Enter credentials directly in this node",
        "type": "manual"
    })
    
    # Add each specific configuration
    for config in enabled_configs:
        options.append({
            "value": config.config_name,
            "label": config.config_name,
            "description": f"{'Default • ' if config.is_default else ''}Created {config.created_at[:10]}",
            "type": "specific",
            "is_default": config.is_default
        })
    
    return {
        "success": True,
        "integration_id": integration_id,
        "has_configs": len(enabled_configs) > 0,
        "options": options,
        "total_configs": len(enabled_configs)
    }


@router.post("/{integration_id}/configurations")
async def create_configuration(integration_id: str, request: IntegrationConfigRequest):
    """
    Create a new configuration for an integration.
    """
    manager = get_integration_manager()
    
    try:
        config_name = manager.add_configuration(
            integration_id=integration_id,
            config_name=request.config_name,
            credentials=request.credentials,
            is_default=request.is_default
        )
        
        return {
            "success": True,
            "message": f"Configuration '{config_name}' created successfully",
            "config_name": config_name
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create configuration: {str(e)}")


@router.put("/{integration_id}/configurations/{config_name}")
async def update_configuration(
    integration_id: str, 
    config_name: str, 
    request: IntegrationConfigUpdateRequest
):
    """
    Update an existing configuration.
    """
    manager = get_integration_manager()
    
    success = manager.update_configuration(
        integration_id=integration_id,
        config_name=config_name,
        credentials=request.credentials,
        is_default=request.is_default,
        enabled=request.enabled
    )
    
    if not success:
        raise HTTPException(
            status_code=404, 
            detail=f"Configuration '{config_name}' not found for integration '{integration_id}'"
        )
    
    return {
        "success": True,
        "message": f"Configuration '{config_name}' updated successfully"
    }


@router.delete("/{integration_id}/configurations/{config_name}")
async def delete_configuration(integration_id: str, config_name: str):
    """
    Delete a configuration.
    """
    manager = get_integration_manager()
    
    success = manager.delete_configuration(integration_id, config_name)
    
    if not success:
        raise HTTPException(
            status_code=404, 
            detail=f"Configuration '{config_name}' not found for integration '{integration_id}'"
        )
    
    return {
        "success": True,
        "message": f"Configuration '{config_name}' deleted successfully"
    }


@router.post("/{integration_id}/test")
async def test_configuration(integration_id: str, request: IntegrationTestRequest):
    """
    Test if credentials are valid for an integration.
    """
    manager = get_integration_manager()
    
    result = manager.test_configuration(integration_id, request.credentials)
    
    return result


@router.post("/refresh")
async def refresh_integrations():
    """
    Refresh the list of discovered integrations.
    Useful when new integration nodes are added.
    """
    manager = get_integration_manager()
    
    # Rediscover integrations
    manager.discover_integrations()
    
    integrations = manager.list_integrations()
    
    return {
        "success": True,
        "message": "Integrations refreshed successfully",
        "total": len(integrations)
    }


@router.get("/{integration_id}/schema")
async def get_integration_schema(integration_id: str):
    """
    Get the configuration schema for an integration.
    This shows what fields are required for configuration.
    """
    manager = get_integration_manager()
    
    metadata = manager.get_integration_metadata(integration_id)
    if not metadata:
        raise HTTPException(status_code=404, detail=f"Integration '{integration_id}' not found")
    
    return {
        "success": True,
        "schema": {
            "credential_fields": metadata['credential_fields'],
            "full_schema": metadata['config_schema']
        }
    }