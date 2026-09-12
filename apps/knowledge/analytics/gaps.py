from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.learning.learning_pipeline import RuleCandidate, EntityCandidate, FactRequirement
from apps.knowledge.analytics.usage import UsageAnalyzer, create_usage_analyzer


@dataclass
class GapRecommendation:
    """A prioritized knowledge gap recommendation."""
    gap_type: str  # missing_rule, missing_entity, missing_fact
    priority: int  # 1 = highest
    gap_id: str
    description: str
    frequency: int
    impact_estimate: str  # estimated resolutions affected
    llm_calls_avoided: int
    confidence: float
    details: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "gap_type": self.gap_type,
            "priority": self.priority,
            "gap_id": self.gap_id,
            "description": self.description,
            "frequency": self.frequency,
            "impact_estimate": self.impact_estimate,
            "llm_calls_avoided": self.llm_calls_avoided,
            "confidence": self.confidence,
            "details": self.details,
        }


class GapAnalyzer:
    """Analyzes missing knowledge gaps and prioritizes them by ROI."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.usage_analyzer = UsageAnalyzer(core)
    
    def analyze_gaps(self) -> dict[str, list[GapRecommendation]]:
        """Analyze all knowledge gaps and return prioritized recommendations."""
        recommendations = {
            "missing_rules": self._analyze_missing_rules(),
            "missing_entities": self._analyze_missing_entities(),
            "missing_facts": self._analyze_missing_facts(),
        }
        
        # Flatten and sort by priority
        all_recs = []
        for gap_type, recs in recommendations.items():
            all_recs.extend(recs)
        
        all_recs.sort(key=lambda r: (r.priority, -r.frequency, -r.llm_calls_avoided))
        
        return {
            "missing_rules": recommendations["missing_rules"],
            "missing_entities": recommendations["missing_entities"],
            "missing_facts": recommendations["missing_facts"],
            "all_prioritized": all_recs,
        }
    
    def _analyze_missing_rules(self) -> list[GapRecommendation]:
        """Analyze missing rule candidates."""
        rule_candidates = self.core.learning_pipeline.get_rule_candidates()
        
        # Group by concept
        by_concept: dict[str, list[RuleCandidate]] = {}
        for rc in rule_candidates:
            by_concept.setdefault(rc.concept, []).append(rc)
        
        recommendations = []
        for concept, candidates in by_concept.items():
            # Aggregate observations
            total_observations = sum(c.observation_count for c in candidates)
            avg_confidence = sum(c.confidence for c in candidates) / len(candidates)
            
            # Estimate impact
            # How many times has this concept been encountered without a rule?
            impact = self._estimate_rule_impact(concept, total_observations)
            
            # Estimate LLM calls avoided
            llm_avoided = min(total_observations, impact)
            
            priority = self._calculate_priority(
                frequency=total_observations,
                impact=impact,
                llm_avoided=llm_avoided,
                confidence=avg_confidence,
            )
            
            recommendations.append(GapRecommendation(
                gap_type="missing_rule",
                priority=priority,
                gap_id=f"rule_{concept.lower()}",
                description=f"Missing deterministic rule for {concept}",
                frequency=total_observations,
                impact_estimate=f"~{impact} resolutions per period",
                llm_calls_avoided=llm_avoided,
                confidence=avg_confidence,
                details={
                    "concept": concept,
                    "entity_slots": list(set(c.entity_slot for c in candidates)),
                    "required_facts": list(set().union(*[set(c.required_facts) for c in candidates])),
                    "candidate_count": len(candidates),
                },
            ))
        
        recommendations.sort(key=lambda r: r.priority)
        return recommendations
    
    def _analyze_missing_entities(self) -> list[GapRecommendation]:
        """Analyze missing entity candidates."""
        entity_candidates = self.core.learning_pipeline.get_entity_candidates()
        
        recommendations = []
        for ec in entity_candidates:
            if ec.observation_count < 2:
                continue
            
            # Estimate impact
            impact = self._estimate_entity_impact(ec)
            llm_avoided = min(ec.observation_count, impact)
            
            priority = self._calculate_priority(
                frequency=ec.observation_count,
                impact=impact,
                llm_avoided=llm_avoided,
                confidence=ec.confidence,
            )
            
            recommendations.append(GapRecommendation(
                gap_type="missing_entity",
                priority=priority,
                gap_id=f"entity_{ec.entity_type.value}_{ec.canonical_id}",
                description=f"Missing {ec.entity_type.value} entity: {ec.entity_text}",
                frequency=ec.observation_count,
                impact_estimate=f"~{impact} resolutions per period",
                llm_calls_avoided=llm_avoided,
                confidence=ec.confidence,
                details={
                    "entity_text": ec.entity_text,
                    "entity_type": ec.entity_type.value,
                    "suggested_canonical_id": ec.canonical_id,
                    "aliases": ec.aliases,
                },
            ))
        
        recommendations.sort(key=lambda r: r.priority)
        return recommendations
    
    def _analyze_missing_facts(self) -> list[GapRecommendation]:
        """Analyze missing fact requirements."""
        fact_requirements = self.core.learning_pipeline.get_fact_requirements()
        
        # Group by fact_key
        by_fact: dict[str, list[FactRequirement]] = {}
        for fr in fact_requirements:
            by_fact.setdefault(fr.fact_key, []).append(fr)
        
        recommendations = []
        for fact_key, reqs in by_fact.items():
            total_freq = len(reqs)
            avg_confidence = sum(r.confidence for r in reqs) / len(reqs)
            
            # Estimate impact
            impact = self._estimate_fact_impact(fact_key, total_freq)
            llm_avoided = min(total_freq, impact)
            
            priority = self._calculate_priority(
                frequency=total_freq,
                impact=impact,
                llm_avoided=llm_avoided,
                confidence=avg_confidence,
            )
            
            recommendations.append(GapRecommendation(
                gap_type="missing_fact",
                priority=priority,
                gap_id=f"fact_{fact_key.replace('.', '_')}",
                description=f"Missing canonical fact: {fact_key}",
                frequency=total_freq,
                impact_estimate=f"~{impact} resolutions per period",
                llm_calls_avoided=llm_avoided,
                confidence=avg_confidence,
                details={
                    "fact_key": fact_key,
                    "fact_type": reqs[0].fact_type if reqs else "unknown",
                    "concepts": list(set(r.concept for r in reqs)),
                    "entities": list(set(r.entity for r in reqs)),
                    "reasons": list(set(r.reason for r in reqs)),
                },
            ))
        
        recommendations.sort(key=lambda r: r.priority)
        return recommendations
    
    def _estimate_rule_impact(self, concept: str, frequency: int) -> int:
        """Estimate how many resolutions a rule would cover."""
        # Look at resolution stats for this concept
        stats = self.core.resolution_index.get_stats()
        total_resolutions = stats.get("total_resolutions", 1)
        
        # Heuristic: if we've seen N observations for this rule gap,
        # it likely affects similar number of resolutions
        return max(frequency, int(total_resolutions * 0.01))
    
    def _estimate_entity_impact(self, entity_candidate: EntityCandidate) -> int:
        """Estimate impact of adding an entity."""
        # Entity would help all resolutions mentioning this entity
        # Use observation count as baseline
        return max(entity_candidate.observation_count * 2, 5)
    
    def _estimate_fact_impact(self, fact_key: str, frequency: int) -> int:
        """Estimate impact of adding a canonical fact."""
        # Fact would enable deterministic resolution for all dependent concepts
        return max(frequency * 3, 10)
    
    def _calculate_priority(self, frequency: int, impact: int, 
                           llm_avoided: int, confidence: float) -> int:
        """Calculate priority score (1 = highest priority)."""
        # Lower number = higher priority
        # Priority based on: frequency, impact, LLM calls avoided, confidence
        score = 0
        
        # Frequency weight (0-100)
        score += min(100, frequency * 5)
        
        # Impact weight (0-100)
        score += min(100, impact)
        
        # LLM avoidance weight (0-100)
        score += min(100, llm_avoided * 2)
        
        # Confidence weight (0-100)
        score += int(confidence * 100)
        
        # Convert to priority (1-5)
        if score >= 300:
            return 1
        elif score >= 200:
            return 2
        elif score >= 100:
            return 3
        elif score >= 50:
            return 4
        else:
            return 5
    
    def generate_roi_report(self) -> dict[str, Any]:
        """Generate ROI report for knowledge gaps."""
        analysis = self.analyze_gaps()
        all_recs = analysis["all_prioritized"]
        
        # Calculate totals
        total_frequency = sum(r.frequency for r in all_recs)
        total_impact = sum(int(r.impact_estimate.split("~")[1].split()[0]) if "~" in r.impact_estimate else 0 for r in all_recs)
        total_llm_avoided = sum(r.llm_calls_avoided for r in all_recs)
        
        # Top priorities
        priority_1 = [r for r in all_recs if r.priority == 1]
        priority_2 = [r for r in all_recs if r.priority == 2]
        
        return {
            "summary": {
                "total_gaps": len(all_recs),
                "total_frequency": total_frequency,
                "total_estimated_impact": total_impact,
                "total_llm_calls_avoidable": total_llm_avoided,
                "priority_1_count": len(priority_1),
                "priority_2_count": len(priority_2),
            },
            "top_priority": [
                {
                    "type": r.gap_type,
                    "description": r.description,
                    "frequency": r.frequency,
                    "impact": r.impact_estimate,
                    "llm_avoided": r.llm_calls_avoided,
                    "confidence": r.confidence,
                }
                for r in priority_1[:5]
            ],
            "next_priority": [
                {
                    "type": r.gap_type,
                    "description": r.description,
                    "frequency": r.frequency,
                    "impact": r.impact_estimate,
                    "llm_avoided": r.llm_calls_avoided,
                    "confidence": r.confidence,
                }
                for r in priority_2[:5]
            ],
            "by_type": {
                "missing_rules": len(analysis["missing_rules"]),
                "missing_entities": len(analysis["missing_entities"]),
                "missing_facts": len(analysis["missing_facts"]),
            },
        }
    
    def get_learning_prioritization(self) -> dict[str, Any]:
        """Get prioritized learning targets."""
        analysis = self.analyze_gaps()
        
        return {
            "rule_gaps": [
                {
                    "concept": r.details.get("concept"),
                    "frequency": r.frequency,
                    "required_facts": r.details.get("required_facts", []),
                    "priority": r.priority,
                }
                for r in analysis["missing_rules"][:10]
            ],
            "entity_gaps": [
                {
                    "entity_text": r.details.get("entity_text"),
                    "entity_type": r.details.get("entity_type"),
                    "frequency": r.frequency,
                    "priority": r.priority,
                }
                for r in analysis["missing_entities"][:10]
            ],
            "fact_gaps": [
                {
                    "fact_key": r.details.get("fact_key"),
                    "fact_type": r.details.get("fact_type"),
                    "concepts": r.details.get("concepts", []),
                    "frequency": r.frequency,
                    "priority": r.priority,
                }
                for r in analysis["missing_facts"][:10]
            ],
        }


def create_gap_analyzer(core: KnowledgeCore) -> GapAnalyzer:
    """Create a gap analyzer."""
    return GapAnalyzer(core)