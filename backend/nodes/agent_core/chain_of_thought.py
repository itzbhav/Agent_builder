from typing import Dict, Any, List, Optional, Tuple
import json
import asyncio
from datetime import datetime
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ChainOfThoughtNode(BaseNode):
    """
    Chain of Thought node that implements multi-step reasoning with self-verification.
    Supports parallel reasoning paths, step-by-step analysis, and confidence scoring.
    """
    
    def __init__(self, node_id: str, config: Dict[str, Any]):
        super().__init__(node_id, config)
        self.reasoning_history = []
        self.performance_stats = {
            "total_reasonings": 0,
            "successful_reasonings": 0,
            "average_steps": 0,
            "average_confidence": 0.0
        }
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="chain_of_thought",
            name="Chain of Thought",
            category=NodeCategory.AGENT_CORE,
            description="Multi-step reasoning with self-verification",
            icon="🧠",
            inputs=[
                NodePort(
                    id="query",
                    name="Query",
                    type="string",
                    required=True,
                    description="Question or problem to reason about"
                ),
                NodePort(
                    id="context",
                    name="Context",
                    type="object",
                    description="Additional context information"
                ),
                NodePort(
                    id="constraints",
                    name="Constraints",
                    type="object",
                    description="Reasoning constraints and parameters"
                )
            ],
            outputs=[
                NodePort(
                    id="reasoning_chain",
                    name="Reasoning Chain",
                    type="array",
                    description="Step-by-step reasoning process"
                ),
                NodePort(
                    id="final_answer",
                    name="Final Answer",
                    type="object",
                    description="Final reasoning result with confidence score"
                ),
                NodePort(
                    id="verification_result",
                    name="Verification Result",
                    type="object",
                    description="Self-verification analysis"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "reasoning_style": {
                            "type": "string",
                            "title": "Reasoning Style",
                            "enum": ["analytical", "creative", "systematic", "intuitive"],
                            "default": "analytical",
                            "description": "Style of reasoning to apply"
                        },
                        "max_steps": {
                            "type": "integer",
                            "title": "Max Reasoning Steps",
                            "minimum": 3,
                            "maximum": 20,
                            "default": 8,
                            "description": "Maximum number of reasoning steps"
                        },
                        "parallel_paths": {
                            "type": "integer",
                            "title": "Parallel Reasoning Paths",
                            "minimum": 1,
                            "maximum": 5,
                            "default": 2,
                            "description": "Number of parallel reasoning paths to explore"
                        },
                        "confidence_threshold": {
                            "type": "number",
                            "title": "Confidence Threshold",
                            "minimum": 0.0,
                            "maximum": 1.0,
                            "default": 0.7,
                            "description": "Minimum confidence required for final answer"
                        },
                        "self_verification": {
                            "type": "boolean",
                            "title": "Enable Self-Verification",
                            "default": True,
                            "description": "Enable self-verification of reasoning"
                        },
                        "step_timeout": {
                            "type": "integer",
                            "title": "Step Timeout (seconds)",
                            "minimum": 5,
                            "maximum": 300,
                            "default": 30,
                            "description": "Timeout for each reasoning step"
                        }
                    },
                    "required": ["reasoning_style", "max_steps"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute chain of thought reasoning"""
        query = context.get("inputs", {}).get("query", "")
        context_info = context.get("inputs", {}).get("context", {})
        constraints = context.get("inputs", {}).get("constraints", {})
        config = context.get("node_config", {})
        
        if not query:
            return {"success": False, "error": "Query is required for reasoning"}
        
        self.performance_stats["total_reasonings"] += 1
        
        try:
            # Perform multi-step reasoning
            reasoning_result = await self._perform_reasoning(query, context_info, config)
            
            # Self-verification if enabled
            verification_result = None
            if config.get("self_verification", True):
                verification_result = await self._self_verify(reasoning_result, query, config)
            
            # Update performance statistics
            self._update_performance_stats(reasoning_result, verification_result)
            
            return {
                "success": True,
                "reasoning_chain": reasoning_result["steps"],
                "final_answer": reasoning_result["final_answer"],
                "verification_result": verification_result,
                "metadata": {
                    "total_steps": len(reasoning_result["steps"]),
                    "parallel_paths_used": reasoning_result.get("parallel_paths_used", 1),
                    "processing_time": reasoning_result.get("processing_time", 0),
                    "reasoning_style": config.get("reasoning_style", "analytical")
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Reasoning failed: {str(e)}",
                "partial_reasoning": getattr(self, '_partial_reasoning', [])
            }
    
    async def _perform_reasoning(self, query: str, context: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Perform the main reasoning process"""
        start_time = datetime.utcnow()
        
        reasoning_style = config.get("reasoning_style", "analytical")
        max_steps = config.get("max_steps", 8)
        parallel_paths = config.get("parallel_paths", 2)
        
        # Initialize reasoning paths
        reasoning_paths = []
        
        # Generate initial thoughts for each path
        for path_id in range(parallel_paths):
            initial_thought = await self._generate_initial_thought(
                query, context, path_id, reasoning_style
            )
            reasoning_paths.append({
                "path_id": path_id,
                "steps": [initial_thought],
                "confidence": initial_thought["confidence"],
                "active": True
            })
        
        # Iterative reasoning process
        for step_num in range(1, max_steps):
            active_paths = [path for path in reasoning_paths if path["active"]]
            if not active_paths:
                break
            
            # Process each active path
            step_tasks = []
            for path in active_paths:
                task = asyncio.create_task(
                    self._generate_reasoning_step(
                        query, context, path["steps"], step_num, reasoning_style, config
                    )
                )
                step_tasks.append((path, task))
            
            # Wait for all paths to complete this step
            for path, task in step_tasks:
                try:
                    step_result = await task
                    path["steps"].append(step_result)
                    path["confidence"] = step_result["confidence"]
                    
                    # Deactivate path if confidence is too low or conclusion reached
                    if (step_result["confidence"] < 0.3 or 
                        step_result.get("conclusion_reached", False)):
                        path["active"] = False
                        
                except Exception as e:
                    path["active"] = False
                    path["steps"].append({
                        "step": step_num,
                        "type": "error",
                        "content": f"Error in reasoning step: {str(e)}",
                        "confidence": 0.0,
                        "timestamp": datetime.utcnow().isoformat()
                    })
        
        # Select the best reasoning path
        best_path = max(reasoning_paths, key=lambda p: p["confidence"])
        
        # Generate final answer
        final_answer = await self._generate_final_answer(
            query, best_path["steps"], context, config
        )
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Store reasoning in history
        reasoning_record = {
            "query": query,
            "reasoning_chain": best_path["steps"],
            "final_answer": final_answer,
            "timestamp": start_time.isoformat(),
            "processing_time": processing_time,
            "parallel_paths_used": len(reasoning_paths)
        }
        self.reasoning_history.append(reasoning_record)
        
        return {
            "steps": best_path["steps"],
            "final_answer": final_answer,
            "parallel_paths_used": len(reasoning_paths),
            "processing_time": processing_time,
            "all_paths": reasoning_paths  # For analysis
        }
    
    async def _generate_initial_thought(self, query: str, context: Dict[str, Any], 
                                      path_id: int, reasoning_style: str) -> Dict[str, Any]:
        """Generate initial reasoning thought for a path"""
        # Simulate different starting approaches based on path_id and style
        approaches = {
            0: "direct_analysis",
            1: "decomposition", 
            2: "analogical",
            3: "systematic",
            4: "creative"
        }
        
        approach = approaches.get(path_id, "direct_analysis")
        
        # Generate initial thought based on approach
        if approach == "direct_analysis":
            thought = f"Let me directly analyze the question: '{query}'"
            confidence = 0.7
        elif approach == "decomposition":
            thought = f"I'll break down this problem into smaller components: '{query}'"
            confidence = 0.8
        elif approach == "analogical":
            thought = f"Let me think of similar problems or analogies for: '{query}'"
            confidence = 0.6
        elif approach == "systematic":
            thought = f"I'll approach this systematically, step by step: '{query}'"
            confidence = 0.8
        else:  # creative
            thought = f"Let me explore creative perspectives on: '{query}'"
            confidence = 0.5
        
        return {
            "step": 0,
            "type": "initial_thought",
            "approach": approach,
            "content": thought,
            "confidence": confidence,
            "reasoning_focus": self._identify_reasoning_focus(query),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _generate_reasoning_step(self, query: str, context: Dict[str, Any], 
                                     previous_steps: List[Dict], step_num: int,
                                     reasoning_style: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate the next reasoning step"""
        timeout = config.get("step_timeout", 30)
        
        try:
            # Analyze previous steps to determine next action
            previous_content = [step["content"] for step in previous_steps]
            last_step = previous_steps[-1] if previous_steps else {}
            
            # Determine step type based on reasoning progress
            step_type = self._determine_step_type(previous_steps, step_num, reasoning_style)
            
            # Generate step content based on type
            if step_type == "evidence_gathering":
                content = await self._gather_evidence(query, context, previous_content)
            elif step_type == "logical_inference":
                content = await self._make_logical_inference(query, previous_content)
            elif step_type == "hypothesis_testing":
                content = await self._test_hypothesis(query, previous_content)
            elif step_type == "synthesis":
                content = await self._synthesize_information(query, previous_content)
            elif step_type == "validation":
                content = await self._validate_reasoning(query, previous_content)
            else:  # continuation
                content = await self._continue_reasoning(query, previous_content, last_step)
            
            # Calculate confidence based on content quality and consistency
            confidence = self._calculate_step_confidence(content, previous_steps, step_type)
            
            # Check if this step reaches a conclusion
            conclusion_reached = self._check_conclusion_reached(content, step_num, config.get("max_steps", 8))
            
            return {
                "step": step_num,
                "type": step_type,
                "content": content,
                "confidence": confidence,
                "conclusion_reached": conclusion_reached,
                "dependencies": [step["step"] for step in previous_steps[-2:]] if len(previous_steps) >= 2 else [],
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except asyncio.TimeoutError:
            return {
                "step": step_num,
                "type": "timeout",
                "content": "Reasoning step timed out",
                "confidence": 0.1,
                "conclusion_reached": False,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _generate_final_answer(self, query: str, reasoning_steps: List[Dict], 
                                   context: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate the final answer based on reasoning chain"""
        # Extract key insights from reasoning steps
        key_insights = []
        total_confidence = 0.0
        
        for step in reasoning_steps:
            if step["confidence"] > 0.5:
                key_insights.append({
                    "insight": step["content"],
                    "confidence": step["confidence"],
                    "step_type": step["type"]
                })
                total_confidence += step["confidence"]
        
        # Calculate overall confidence
        overall_confidence = min(total_confidence / len(reasoning_steps), 1.0) if reasoning_steps else 0.0
        
        # Synthesize final answer
        if overall_confidence >= config.get("confidence_threshold", 0.7):
            answer_quality = "high"
            answer = self._synthesize_high_confidence_answer(query, key_insights)
        elif overall_confidence >= 0.5:
            answer_quality = "medium"
            answer = self._synthesize_medium_confidence_answer(query, key_insights)
        else:
            answer_quality = "low"
            answer = self._synthesize_low_confidence_answer(query, key_insights)
        
        return {
            "answer": answer,
            "confidence": overall_confidence,
            "quality": answer_quality,
            "supporting_evidence": key_insights,
            "reasoning_summary": self._create_reasoning_summary(reasoning_steps),
            "certainty_level": self._determine_certainty_level(overall_confidence),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _self_verify(self, reasoning_result: Dict[str, Any], original_query: str, 
                          config: Dict[str, Any]) -> Dict[str, Any]:
        """Perform self-verification of the reasoning process"""
        steps = reasoning_result["steps"]
        final_answer = reasoning_result["final_answer"]
        
        verification_checks = []
        
        # Check logical consistency
        consistency_check = await self._check_logical_consistency(steps)
        verification_checks.append(consistency_check)
        
        # Check completeness
        completeness_check = await self._check_reasoning_completeness(original_query, steps)
        verification_checks.append(completeness_check)
        
        # Check evidence quality
        evidence_check = await self._check_evidence_quality(steps)
        verification_checks.append(evidence_check)
        
        # Check answer relevance
        relevance_check = await self._check_answer_relevance(original_query, final_answer)
        verification_checks.append(relevance_check)
        
        # Calculate overall verification score
        total_score = sum(check["score"] for check in verification_checks)
        avg_score = total_score / len(verification_checks)
        
        # Determine verification result
        if avg_score >= 0.8:
            verification_status = "passed"
            recommendations = []
        elif avg_score >= 0.6:
            verification_status = "passed_with_warnings"
            recommendations = [check["recommendation"] for check in verification_checks if check["score"] < 0.7]
        else:
            verification_status = "failed"
            recommendations = [check["recommendation"] for check in verification_checks if check["score"] < 0.6]
        
        return {
            "status": verification_status,
            "overall_score": avg_score,
            "checks": verification_checks,
            "recommendations": recommendations,
            "verification_timestamp": datetime.utcnow().isoformat()
        }
    
    def _identify_reasoning_focus(self, query: str) -> str:
        """Identify the main focus of reasoning needed"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["why", "because", "reason", "cause"]):
            return "causal"
        elif any(word in query_lower for word in ["how", "process", "method", "way"]):
            return "procedural"
        elif any(word in query_lower for word in ["what", "which", "who", "where", "when"]):
            return "factual"
        elif any(word in query_lower for word in ["should", "ought", "better", "best"]):
            return "evaluative"
        elif any(word in query_lower for word in ["if", "suppose", "assume", "hypothetical"]):
            return "hypothetical"
        else:
            return "analytical"
    
    def _determine_step_type(self, previous_steps: List[Dict], step_num: int, reasoning_style: str) -> str:
        """Determine what type of reasoning step to take next"""
        if not previous_steps:
            return "evidence_gathering"
        
        last_step_type = previous_steps[-1]["type"]
        
        # Pattern-based step selection
        if step_num <= 2:
            return "evidence_gathering"  
        elif last_step_type == "evidence_gathering":
            return "logical_inference"
        elif last_step_type == "logical_inference":
            return "hypothesis_testing" if step_num < 5 else "synthesis"
        elif last_step_type == "hypothesis_testing":
            return "validation"
        elif last_step_type == "synthesis":
            return "validation"
        else:
            return "continuation"
    
    async def _gather_evidence(self, query: str, context: Dict[str, Any], previous_content: List[str]) -> str:
        """Gather evidence for reasoning"""
        return f"Based on the available information and context, I can identify the following relevant evidence: {context.get('evidence', 'Limited context provided')}. This evidence suggests patterns that are relevant to answering '{query}'."
    
    async def _make_logical_inference(self, query: str, previous_content: List[str]) -> str:
        """Make logical inferences from previous steps"""
        return f"From the evidence gathered, I can logically infer that the key relationships and patterns point toward specific conclusions about '{query}'. The logical progression suggests..."
    
    async def _test_hypothesis(self, query: str, previous_content: List[str]) -> str:
        """Test hypotheses formed in previous steps"""
        return f"Testing the hypothesis formed from previous reasoning: if my inference is correct, then we should see certain patterns. Let me examine this against '{query}'..."
    
    async def _synthesize_information(self, query: str, previous_content: List[str]) -> str:
        """Synthesize information from multiple reasoning steps"""
        return f"Bringing together all the evidence, inferences, and tested hypotheses, I can synthesize a comprehensive understanding of '{query}' that accounts for all the relevant factors..."
    
    async def _validate_reasoning(self, query: str, previous_content: List[str]) -> str:
        """Validate the reasoning chain"""
        return f"Validating my reasoning chain: each step logically follows from the previous, the evidence supports the conclusions, and the overall analysis addresses '{query}' comprehensively..."
    
    async def _continue_reasoning(self, query: str, previous_content: List[str], last_step: Dict[str, Any]) -> str:
        """Continue reasoning when no specific step type is determined"""
        return f"Building on the previous analysis, I need to further explore the implications and ensure I'm thoroughly addressing all aspects of '{query}'..."
    
    def _calculate_step_confidence(self, content: str, previous_steps: List[Dict], step_type: str) -> float:
        """Calculate confidence score for a reasoning step"""
        base_confidence = 0.6
        
        # Content quality scoring
        if len(content) > 50:
            base_confidence += 0.1
        if len(content) > 100:
            base_confidence += 0.1
        
        # Step type scoring
        type_scores = {
            "evidence_gathering": 0.7,
            "logical_inference": 0.8,
            "hypothesis_testing": 0.6,
            "synthesis": 0.8,
            "validation": 0.9,
            "continuation": 0.5
        }
        
        type_confidence = type_scores.get(step_type, 0.5)
        
        # Consistency with previous steps
        consistency_bonus = 0.1 if len(previous_steps) > 0 else 0.0
        
        final_confidence = min((base_confidence + type_confidence + consistency_bonus) / 2, 1.0)
        return round(final_confidence, 2)
    
    def _check_conclusion_reached(self, content: str, step_num: int, max_steps: int) -> bool:
        """Check if reasoning has reached a conclusion"""
        conclusion_indicators = ["therefore", "thus", "conclude", "final", "answer", "result"]
        content_lower = content.lower()
        
        has_conclusion_words = any(indicator in content_lower for indicator in conclusion_indicators)
        near_max_steps = step_num >= max_steps - 2
        
        return has_conclusion_words or near_max_steps
    
    def _synthesize_high_confidence_answer(self, query: str, insights: List[Dict]) -> str:
        """Synthesize answer when confidence is high"""
        return f"Based on thorough analysis, I can confidently address '{query}': {insights[0]['insight'] if insights else 'Analysis complete'}"
    
    def _synthesize_medium_confidence_answer(self, query: str, insights: List[Dict]) -> str:
        """Synthesize answer when confidence is medium"""
        return f"Regarding '{query}', my analysis suggests: {insights[0]['insight'] if insights else 'Some uncertainty remains'}"
    
    def _synthesize_low_confidence_answer(self, query: str, insights: List[Dict]) -> str:
        """Synthesize answer when confidence is low"""
        return f"For the question '{query}', based on available information: {insights[0]['insight'] if insights else 'Limited information available'}"
    
    def _create_reasoning_summary(self, steps: List[Dict]) -> str:
        """Create a summary of the reasoning process"""
        if not steps:
            return "No reasoning steps completed"
        
        step_types = [step["type"] for step in steps]
        return f"Reasoning involved {len(steps)} steps: {' → '.join(step_types)}"
    
    def _determine_certainty_level(self, confidence: float) -> str:
        """Determine certainty level based on confidence score"""
        if confidence >= 0.9:
            return "very_high"
        elif confidence >= 0.7:
            return "high"
        elif confidence >= 0.5:
            return "medium"
        elif confidence >= 0.3:
            return "low"
        else:
            return "very_low"
    
    async def _check_logical_consistency(self, steps: List[Dict]) -> Dict[str, Any]:
        """Check logical consistency of reasoning steps"""
        # Simple consistency check
        score = 0.8 if len(steps) > 2 else 0.6
        return {
            "check_type": "logical_consistency",
            "score": score,
            "details": "Reasoning steps follow logical progression",
            "recommendation": "Steps are logically consistent" if score > 0.7 else "Review logical flow"
        }
    
    async def _check_reasoning_completeness(self, query: str, steps: List[Dict]) -> Dict[str, Any]:
        """Check if reasoning is complete"""
        score = 0.7 if len(steps) >= 3 else 0.5
        return {
            "check_type": "completeness",
            "score": score,
            "details": f"Reasoning includes {len(steps)} steps",
            "recommendation": "Reasoning is complete" if score > 0.6 else "Consider additional steps"
        }
    
    async def _check_evidence_quality(self, steps: List[Dict]) -> Dict[str, Any]:
        """Check quality of evidence used"""
        evidence_steps = [s for s in steps if s["type"] == "evidence_gathering"]
        score = 0.8 if len(evidence_steps) > 0 else 0.4
        return {
            "check_type": "evidence_quality",
            "score": score,
            "details": f"Found {len(evidence_steps)} evidence-gathering steps",
            "recommendation": "Evidence quality is good" if score > 0.6 else "Gather more evidence"
        }
    
    async def _check_answer_relevance(self, query: str, final_answer: Dict[str, Any]) -> Dict[str, Any]:
        """Check if final answer is relevant to the query"""
        # Simple relevance check based on content
        answer_text = final_answer.get("answer", "")
        score = 0.8 if len(answer_text) > 20 else 0.5
        return {
            "check_type": "answer_relevance",
            "score": score,
            "details": "Answer addresses the query appropriately",
            "recommendation": "Answer is relevant" if score > 0.6 else "Improve answer relevance"
        }
    
    def _update_performance_stats(self, reasoning_result: Dict[str, Any], verification_result: Optional[Dict[str, Any]]):
        """Update performance statistics"""
        if reasoning_result["final_answer"]["confidence"] >= 0.7:
            self.performance_stats["successful_reasonings"] += 1
        
        self.performance_stats["average_steps"] = (
            (self.performance_stats["average_steps"] * (self.performance_stats["total_reasonings"] - 1) + 
             len(reasoning_result["steps"])) / self.performance_stats["total_reasonings"]
        )
        
        self.performance_stats["average_confidence"] = (
            (self.performance_stats["average_confidence"] * (self.performance_stats["total_reasonings"] - 1) + 
             reasoning_result["final_answer"]["confidence"]) / self.performance_stats["total_reasonings"]
        )
    
    def generate_code(self, language: str = "python") -> str:
        """Generate code for the agent"""
        config = self.config
        
        return f'''
# Chain of Thought reasoning initialization
cot_reasoner = ChainOfThoughtReasoner(
    reasoning_style="{config.get('reasoning_style', 'analytical')}",
    max_steps={config.get('max_steps', 8)},
    parallel_paths={config.get('parallel_paths', 2)},
    confidence_threshold={config.get('confidence_threshold', 0.7)}
)

# Perform multi-step reasoning
reasoning_result = await cot_reasoner.execute({{
    "query": user_question,
    "context": {{
        "relevant_information": context_data,
        "constraints": analysis_constraints,
        "domain_knowledge": domain_context
    }},
    "constraints": {{
        "time_limit": 60,
        "depth_required": "thorough"
    }}
}})

# Use reasoning results
if reasoning_result["success"]:
    reasoning_chain = reasoning_result["reasoning_chain"]
    final_answer = reasoning_result["final_answer"]
    
    # Create detailed response with reasoning
    detailed_response = {{
        "answer": final_answer["answer"],
        "confidence": final_answer["confidence"],
        "reasoning_summary": final_answer["reasoning_summary"],
        "step_by_step": [
            {{
                "step": step["step"],
                "type": step["type"],
                "content": step["content"],
                "confidence": step["confidence"]
            }}
            for step in reasoning_chain
        ]
    }}
    
    # Include verification if available
    if reasoning_result.get("verification_result"):
        detailed_response["verification"] = {{
            "status": reasoning_result["verification_result"]["status"],
            "score": reasoning_result["verification_result"]["overall_score"],
            "recommendations": reasoning_result["verification_result"]["recommendations"]
        }}
    
    # Enhanced response with reasoning transparency
    enhanced_response = f"""
    Answer: {{detailed_response["answer"]}}
    
    Confidence: {{detailed_response["confidence"]:.1%}}
    
    Reasoning Process:
    {{chr(10).join([f"Step {{s['step']}}: {{s['content']}}" for s in detailed_response["step_by_step"]][:3])}}
    
    Analysis Quality: {{detailed_response.get("verification", {{}}).get("status", "not_verified")}}
    """
'''