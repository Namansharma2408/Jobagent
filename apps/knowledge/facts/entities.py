from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EntityType(str, Enum):
    SKILL = "skill"
    COUNTRY = "country"
    CITY = "city"
    STATE = "state"
    COMPANY = "company"
    UNIVERSITY = "university"
    DEGREE = "degree"
    CERTIFICATION = "certification"
    LANGUAGE = "language"
    TECHNOLOGY = "technology"
    FRAMEWORK = "framework"
    TOOL = "tool"
    PLATFORM = "platform"
    DATABASE = "database"
    CLOUD = "cloud"
    METHODOLOGY = "methodology"
    OTHER = "other"


@dataclass
class EntityAlias:
    alias: str
    confidence: float = 1.0
    source: str = "manual"
    created_at: str = ""
    usage_count: int = 0
    last_used: str = ""
    status: str = "authoritative"  # candidate, authoritative


@dataclass
class CanonicalEntity:
    id: str
    name: str
    entity_type: EntityType
    aliases: list[EntityAlias] = field(default_factory=list)
    attributes: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    source: str = "manual"
    confidence: float = 1.0
    status: str = "active"  # active, deprecated, merged

    def add_alias(self, alias: str, confidence: float = 1.0, source: str = "manual", status: str = "authoritative") -> None:
        alias_lower = alias.lower().strip()
        if not alias_lower:
            return
        for existing in self.aliases:
            if existing.alias.lower() == alias_lower:
                if confidence > existing.confidence:
                    existing.confidence = confidence
                return
        import time
        # Default status: authoritative for built-in/manual, candidate for learned
        if status == "authoritative":
            final_status = "authoritative"
        else:
            final_status = "candidate" if source == "learned" else status
        self.aliases.append(EntityAlias(
            alias=alias,
            confidence=confidence,
            source=source,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            status=final_status,
        ))
        self.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def get_all_names(self, include_candidates: bool = False) -> list[str]:
        names = [self.name.lower(), self.id.lower()]
        for a in self.aliases:
            if include_candidates or a.status == "authoritative":
                names.append(a.alias.lower())
        return list(set(names))

    def get_authoritative_names(self) -> list[str]:
        """Get only authoritative names (excludes candidate aliases)."""
        return self.get_all_names(include_candidates=False)

    def get_candidate_names(self) -> list[str]:
        """Get only candidate alias names."""
        names = []
        for a in self.aliases:
            if a.status == "candidate":
                names.append(a.alias.lower())
        return names

    def promote_alias(self, alias: str) -> bool:
        """Promote a candidate alias to authoritative."""
        alias_lower = alias.lower().strip()
        for a in self.aliases:
            if a.alias.lower() == alias_lower and a.status == "candidate":
                a.status = "authoritative"
                a.confidence = min(1.0, a.confidence + 0.1)
                import time
                a.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                self.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                return True
        return False

    def suspend_alias(self, alias: str) -> bool:
        """Suspend an authoritative alias (mark as deprecated)."""
        alias_lower = alias.lower().strip()
        for a in self.aliases:
            if a.alias.lower() == alias_lower and a.status == "authoritative":
                a.status = "suspended"
                import time
                self.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                return True
        return False

    def matches(self, text: str) -> bool:
        text_lower = text.lower().strip()
        return text_lower in self.get_all_names()


class EntityRegistry:
    """
    Registry of canonical entities with aliases.
    
    Provides deterministic entity normalization.
    """

    def __init__(self) -> None:
        self._entities: dict[str, CanonicalEntity] = {}
        self._id_to_entity: dict[str, CanonicalEntity] = {}
        self._name_index: dict[str, str] = {}  # normalized name -> entity_id
        self._initialized = False

    def initialize_defaults(self) -> None:
        if self._initialized:
            return

        import time
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # Skills
        skills = [
            ("python", "Python", EntityType.SKILL, ["python3", "py"]),
            ("javascript", "JavaScript", EntityType.SKILL, ["js", "ecmascript"]),
            ("typescript", "TypeScript", EntityType.SKILL, ["ts"]),
            ("react", "React", EntityType.FRAMEWORK, ["reactjs", "react.js"]),
            ("react_native", "React Native", EntityType.FRAMEWORK, ["react native"]),
            ("node.js", "Node.js", EntityType.TECHNOLOGY, ["nodejs", "node"]),
            ("django", "Django", EntityType.FRAMEWORK, []),
            ("postgresql", "PostgreSQL", EntityType.DATABASE, ["postgres", "psql"]),
            ("mongodb", "MongoDB", EntityType.DATABASE, ["mongo"]),
            ("docker", "Docker", EntityType.TOOL, []),
            ("kubernetes", "Kubernetes", EntityType.PLATFORM, ["k8s"]),
            ("aws", "AWS", EntityType.CLOUD, ["amazon web services"]),
            ("git", "Git", EntityType.TOOL, []),
            ("ci/cd", "CI/CD", EntityType.METHODOLOGY, ["cicd", "continuous integration"]),
            ("agile", "Agile", EntityType.METHODOLOGY, ["agile methodologies"]),
            ("rest", "REST", EntityType.TECHNOLOGY, ["restful", "rest api"]),
            ("graphql", "GraphQL", EntityType.TECHNOLOGY, []),
            ("microservices", "Microservices", EntityType.METHODOLOGY, []),
            ("sql", "SQL", EntityType.TECHNOLOGY, ["structured query language"]),
            ("html", "HTML", EntityType.TECHNOLOGY, []),
            ("css", "CSS", EntityType.TECHNOLOGY, []),
            ("c++", "C++", EntityType.SKILL, ["cpp", "cplusplus"]),
            ("java", "Java", EntityType.SKILL, []),
            ("go", "Go", EntityType.SKILL, ["golang"]),
            ("rust", "Rust", EntityType.SKILL, []),
            ("redis", "Redis", EntityType.DATABASE, []),
            ("neo4j", "Neo4j", EntityType.DATABASE, []),
            ("next.js", "Next.js", EntityType.FRAMEWORK, ["nextjs"]),
            ("fastapi", "FastAPI", EntityType.FRAMEWORK, []),
            ("tailwind", "Tailwind CSS", EntityType.FRAMEWORK, ["tailwind css", "tailwindcss"]),
            ("framer", "Framer Motion", EntityType.FRAMEWORK, ["framer motion"]),
            ("gsap", "GSAP", EntityType.FRAMEWORK, ["greensock"]),
            ("rag", "RAG", EntityType.TECHNOLOGY, ["retrieval augmented generation"]),
            ("langchain", "LangChain", EntityType.FRAMEWORK, []),
            ("ollama", "Ollama", EntityType.TOOL, []),
            ("multi-agent", "Multi-Agent Systems", EntityType.TECHNOLOGY, []),
            ("ml", "Machine Learning", EntityType.TECHNOLOGY, ["machine learning"]),
            ("applied ml", "Applied Machine Learning", EntityType.TECHNOLOGY, []),
            ("linux", "Linux", EntityType.PLATFORM, []),
            ("github", "GitHub", EntityType.PLATFORM, []),
        ]

        for eid, name, etype, aliases in skills:
            entity = CanonicalEntity(
                id=eid,
                name=name,
                entity_type=etype,
                created_at=now,
                updated_at=now,
                source="default",
            )
            for alias in aliases:
                entity.add_alias(alias, source="default")
            self._entities[eid] = entity
            self._id_to_entity[eid] = entity
            self._name_index[eid.lower()] = eid
            self._name_index[name.lower()] = eid
            for alias in aliases:
                self._name_index[alias.lower()] = eid

        # Countries
        countries = [
            ("india", "India", EntityType.COUNTRY, ["in", "bharat"]),
            ("united_states", "United States", EntityType.COUNTRY, ["usa", "us", "america", "united states of america"]),
            ("uk", "United Kingdom", EntityType.COUNTRY, ["united kingdom", "great britain", "britain", "gb"]),
            ("canada", "Canada", EntityType.COUNTRY, ["ca"]),
            ("australia", "Australia", EntityType.COUNTRY, ["au"]),
            ("germany", "Germany", EntityType.COUNTRY, ["de", "deutschland"]),
            ("france", "France", EntityType.COUNTRY, ["fr"]),
            ("japan", "Japan", EntityType.COUNTRY, ["jp"]),
            ("china", "China", EntityType.COUNTRY, ["cn"]),
            ("singapore", "Singapore", EntityType.COUNTRY, ["sg"]),
            ("netherlands", "Netherlands", EntityType.COUNTRY, ["nl", "holland"]),
            ("sweden", "Sweden", EntityType.COUNTRY, ["se"]),
            ("switzerland", "Switzerland", EntityType.COUNTRY, ["ch"]),
            ("uae", "United Arab Emirates", EntityType.COUNTRY, ["united arab emirates"]),
        ]

        for eid, name, etype, aliases in countries:
            entity = CanonicalEntity(
                id=eid,
                name=name,
                entity_type=etype,
                created_at=now,
                updated_at=now,
                source="default",
            )
            for alias in aliases:
                entity.add_alias(alias, source="default")
            self._entities[eid] = entity
            self._id_to_entity[eid] = entity
            self._name_index[eid.lower()] = eid
            self._name_index[name.lower()] = eid
            for alias in aliases:
                self._name_index[alias.lower()] = eid

        # Cities
        cities = [
            ("bhilai", "Bhilai", EntityType.CITY, []),
            ("kurukshetra", "Kurukshetra", EntityType.CITY, []),
            ("bangalore", "Bangalore", EntityType.CITY, ["bengaluru"]),
            ("mumbai", "Mumbai", EntityType.CITY, ["bombay"]),
            ("delhi", "Delhi", EntityType.CITY, ["new delhi"]),
            ("hyderabad", "Hyderabad", EntityType.CITY, []),
            ("chennai", "Chennai", EntityType.CITY, ["madras"]),
            ("pune", "Pune", EntityType.CITY, []),
            ("gurgaon", "Gurgaon", EntityType.CITY, ["gurugram"]),
        ]

        for eid, name, etype, aliases in cities:
            entity = CanonicalEntity(
                id=eid,
                name=name,
                entity_type=etype,
                created_at=now,
                updated_at=now,
                source="default",
            )
            for alias in aliases:
                entity.add_alias(alias, source="default")
            self._entities[eid] = entity
            self._id_to_entity[eid] = entity
            self._name_index[eid.lower()] = eid
            self._name_index[name.lower()] = eid
            for alias in aliases:
                self._name_index[alias.lower()] = eid

        # States
        states = [
            ("chhattisgarh", "Chhattisgarh", EntityType.STATE, ["cg"]),
            ("haryana", "Haryana", EntityType.STATE, ["hr"]),
            ("karnataka", "Karnataka", EntityType.STATE, ["ka"]),
            ("maharashtra", "Maharashtra", EntityType.STATE, ["mh"]),
            ("delhi_ncr", "Delhi NCR", EntityType.STATE, ["delhi", "ncr"]),
            ("telangana", "Telangana", EntityType.STATE, ["tg"]),
            ("tamil_nadu", "Tamil Nadu", EntityType.STATE, ["tn"]),
        ]

        for eid, name, etype, aliases in states:
            entity = CanonicalEntity(
                id=eid,
                name=name,
                entity_type=etype,
                created_at=now,
                updated_at=now,
                source="default",
            )
            for alias in aliases:
                entity.add_alias(alias, source="default")
            self._entities[eid] = entity
            self._id_to_entity[eid] = entity
            self._name_index[eid.lower()] = eid
            self._name_index[name.lower()] = eid
            for alias in aliases:
                self._name_index[alias.lower()] = eid

        # Companies
        companies = [
            ("ecera_systems", "Ecera Systems", EntityType.COMPANY, []),
            ("iit_bhilai", "Indian Institute of Technology (IIT), Bhilai", EntityType.UNIVERSITY, ["iit bhilai", "iitbhilai"]),
        ]

        for eid, name, etype, aliases in companies:
            entity = CanonicalEntity(
                id=eid,
                name=name,
                entity_type=etype,
                created_at=now,
                updated_at=now,
                source="default",
            )
            for alias in aliases:
                entity.add_alias(alias, source="default")
            self._entities[eid] = entity
            self._id_to_entity[eid] = entity
            self._name_index[eid.lower()] = eid
            self._name_index[name.lower()] = eid
            for alias in aliases:
                self._name_index[alias.lower()] = eid

        self._initialized = True

    def get(self, entity_id: str) -> CanonicalEntity | None:
        self.initialize_defaults()
        return self._id_to_entity.get(entity_id)

    def get_by_name(self, name: str) -> CanonicalEntity | None:
        self.initialize_defaults()
        normalized = name.lower().strip()
        entity_id = self._name_index.get(normalized)
        if entity_id:
            return self._id_to_entity.get(entity_id)
        return None

    def resolve(self, text: str) -> CanonicalEntity | None:
        """Resolve text to a canonical entity."""
        self.initialize_defaults()
        return self.get_by_name(text)

    def find_in_text(self, text: str) -> list[CanonicalEntity]:
        """Find all entities mentioned in text."""
        self.initialize_defaults()
        import re
        text_lower = text.lower()
        found: list[CanonicalEntity] = []
        seen_ids = set()
        matched_spans: list[tuple[int, int]] = []  # (start, end) positions of matches

        # Sort by name length descending to match longer names first
        sorted_names = sorted(self._name_index.items(), key=lambda x: -len(x[0]))

        for name, eid in sorted_names:
            if eid in seen_ids:
                continue
            # Use word boundary matching to avoid partial matches like "de" in "code"
            pattern = r'(?<![a-z0-9])' + re.escape(name) + r'(?![a-z0-9])'
            for match in re.finditer(pattern, text_lower):
                start, end = match.span()
                # Check if this match overlaps with an already matched longer entity
                overlaps = False
                for m_start, m_end in matched_spans:
                    if not (end <= m_start or start >= m_end):
                        overlaps = True
                        break
                if overlaps:
                    continue
                entity = self._id_to_entity.get(eid)
                if entity:
                    found.append(entity)
                    seen_ids.add(eid)
                    matched_spans.append((start, end))

        return found

    def add_entity(self, entity: CanonicalEntity) -> None:
        self.initialize_defaults()
        self._entities[entity.id] = entity
        self._id_to_entity[entity.id] = entity
        self._name_index[entity.id.lower()] = entity.id
        self._name_index[entity.name.lower()] = entity.id
        for alias in entity.aliases:
            if alias.status == "authoritative":
                self._name_index[alias.alias.lower()] = entity.id

    def add_alias(self, entity_id: str, alias: str, confidence: float = 0.8, source: str = "learned", status: str = "candidate") -> bool:
        self.initialize_defaults()
        entity = self._id_to_entity.get(entity_id)
        if not entity:
            return False
        entity.add_alias(alias, confidence, source, status)
        # Only add to name_index if authoritative
        if status == "authoritative" or (source != "learned" and status == "candidate"):
            self._name_index[alias.lower()] = entity_id
        return True

    def promote_alias(self, entity_id: str, alias: str) -> bool:
        """Promote a candidate alias to authoritative."""
        self.initialize_defaults()
        entity = self._id_to_entity.get(entity_id)
        if not entity:
            return False
        success = entity.promote_alias(alias)
        if success:
            # Add to name_index
            self._name_index[alias.lower()] = entity_id
        return success

    def suspend_alias(self, entity_id: str, alias: str) -> bool:
        """Suspend an authoritative alias."""
        self.initialize_defaults()
        entity = self._id_to_entity.get(entity_id)
        if not entity:
            return False
        success = entity.suspend_alias(alias)
        if success:
            # Remove from name_index
            self._name_index.pop(alias.lower(), None)
        return success

    def all_entities(self) -> list[CanonicalEntity]:
        self.initialize_defaults()
        return list(self._entities.values())

    def get_by_type(self, entity_type: EntityType) -> list[CanonicalEntity]:
        self.initialize_defaults()
        return [e for e in self._entities.values() if e.entity_type == entity_type]


_global_registry: EntityRegistry | None = None


def get_entity_registry() -> EntityRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = EntityRegistry()
    return _global_registry