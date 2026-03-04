"""
agents.py — 혜택레이더 멀티에이전트 시스템
AI 통합민원플랫폼 공모전 트랙2

아키텍처:
  OrchestratorAgent
    ├── IntentClassifierAgent   : 사용자 의도 분류 (민원신청/혜택검색/서류확인/일반질문)
    ├── ServiceMatcherAgent     : 정부24 DB RAG 검색 + 자격요건 매칭
    ├── DocCheckerAgent         : 서류 목록 생성 + 자격 요건 확인
    ├── ProcessRouterAgent      : 복합민원 분해 + 처리 경로 라우팅
    └── TrustValidatorAgent     : 출처 검증 + Confidence Score 계산 + HITL 판단
"""

from groq import Groq
from vector_db import search, build_db
import json
import re


# ── 공통 유틸 ────────────────────────────────────────────────────

def _call_llm(client: Groq, system: str, user: str, max_tokens: int = 600) -> str:
    """Groq LLM 단일 호출 래퍼."""
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
    )
    return resp.choices[0].message.content.strip()


# ══════════════════════════════════════════════════════════════════
# 1. IntentClassifierAgent
# ══════════════════════════════════════════════════════════════════
class IntentClassifierAgent:
    """
    사용자 메시지의 의도를 분류한다.
    반환 intent 종류:
      - benefit_search   : 혜택/지원금 검색
      - complaint_apply  : 민원 신청/처리
      - doc_check        : 서류 확인
      - status_inquiry   : 처리 현황 조회
      - general_question : 일반 질문
    """

    SYSTEM = (
        "당신은 정부 민원 의도 분류 전문가입니다. "
        "사용자 메시지를 분석하여 반드시 아래 JSON 형식으로만 응답하세요. "
        "다른 텍스트는 절대 포함하지 마세요.\n"
        '{"intent": "<intent>", "confidence": <0.0~1.0>, "keywords": ["<keyword1>", ...]}'
        "\n\nintent 목록: benefit_search | complaint_apply | doc_check | status_inquiry | general_question"
    )

    def __init__(self, client: Groq):
        self.client = client
        self.name = "IntentClassifierAgent"

    def run(self, message: str, history: list) -> dict:
        history_text = "\n".join(
            [f"{m['role'].upper()}: {m['content'][:80]}" for m in history[-4:]]
        )
        user_prompt = f"이전 대화:\n{history_text}\n\n현재 메시지: {message}"
        raw = _call_llm(self.client, self.SYSTEM, user_prompt, max_tokens=200)
        try:
            # JSON 블록만 추출
            m = re.search(r'\{.*\}', raw, re.DOTALL)
            result = json.loads(m.group()) if m else {}
        except Exception:
            result = {}
        return {
            "agent": self.name,
            "intent": result.get("intent", "general_question"),
            "confidence": result.get("confidence", 0.5),
            "keywords": result.get("keywords", []),
        }


# ══════════════════════════════════════════════════════════════════
# 2. ServiceMatcherAgent
# ══════════════════════════════════════════════════════════════════
class ServiceMatcherAgent:
    """
    정부24 DB에서 RAG 검색으로 관련 혜택·서비스를 찾고
    사용자 프로필과 자격요건을 매칭한다.

    정부24 DB 주요 필드 활용:
      - 서비스명, 서비스내용요약 : 매칭 핵심 필드
      - 지원대상               : 자격요건 필터링
      - 신청시기               : D-day 계산
      - 관리기관명             : 담당 기관 라우팅
      - 안내페이지             : 신청 링크 제공
      - 구비서류               : DocCheckerAgent에 전달
    """

    SYSTEM = (
        "당신은 정부 복지 서비스 매칭 전문가입니다. "
        "제공된 DB 검색 결과만을 근거로 답변하세요. "
        "DB에 없는 내용은 절대 생성하지 마세요. "
        "불확실한 내용은 '확인 필요'로 명시하세요. "
        "한국어로만 응답하세요."
    )

    def __init__(self, client: Groq, collection):
        self.client = client
        self.collection = collection
        self.name = "ServiceMatcherAgent"

    def run(self, query: str, profile: dict, n_results: int = 8) -> dict:
        region = profile.get("거주지", "")
        situation = profile.get("상황", "")

        # 1) 지역 특화 검색
        regional_query = f"{region} {query}"
        regional_results = search(
            self.collection, regional_query,
            n_results=n_results, profile=profile, region=region
        )

        # 2) 전국 검색 (부족할 때 보완)
        if len(regional_results) < 4:
            national_results = search(
                self.collection, query,
                n_results=n_results, profile=profile, region=region
            )
            # 중복 제거 후 병합
            seen = {r["서비스명"] for r in regional_results}
            for r in national_results:
                if r["서비스명"] not in seen:
                    regional_results.append(r)
                    seen.add(r["서비스명"])

        results = regional_results[:n_results]

        # 3) LLM으로 적합도 평가 및 요약
        if results:
            db_ctx = "\n".join([
                f"[{i+1}] 서비스명: {r['서비스명']}\n"
                f"    내용: {r['서비스내용요약'][:100]}\n"
                f"    대상: {r['지원대상'][:80]}\n"
                f"    기관: {r['관리기관명']}"
                for i, r in enumerate(results[:6])
            ])
            summary = _call_llm(
                self.client, self.SYSTEM,
                f"프로필: {json.dumps(profile, ensure_ascii=False)}\n"
                f"검색 질의: {query}\n\n"
                f"DB 검색 결과:\n{db_ctx}\n\n"
                f"위 결과 중 이 사람에게 가장 적합한 3가지를 골라 "
                f"'서비스명: 한줄 이유' 형식으로 나열하세요.",
                max_tokens=400,
            )
        else:
            summary = "해당 조건에 맞는 혜택을 DB에서 찾을 수 없습니다."

        return {
            "agent": self.name,
            "results": results,
            "summary": summary,
            "source": "정부24 수혜서비스 DB (RAG 검색)",
            "query_used": regional_query,
        }


# ══════════════════════════════════════════════════════════════════
# 3. DocCheckerAgent
# ══════════════════════════════════════════════════════════════════
class DocCheckerAgent:
    """
    특정 서비스의 구비서류를 확인하고,
    DB에 없을 경우 LLM으로 보완 생성한다.
    모든 AI 생성 서류에는 'AI생성-확인필요' 플래그를 붙인다.
    """

    SYSTEM = (
        "당신은 행정 서류 전문가입니다. "
        "반드시 공식 행정서류만 안내하세요. "
        "불확실한 서류는 반드시 '(확인 필요)' 표시를 붙이세요. "
        "한국어로만 응답하세요."
    )

    def __init__(self, client: Groq):
        self.client = client
        self.name = "DocCheckerAgent"

    def run(self, service: dict, profile: dict) -> dict:
        db_docs = service.get("구비서류", "")
        service_name = service.get("서비스명", "")

        # DB 원본 우선
        if db_docs and len(db_docs.strip()) > 10:
            items = self._parse_docs(db_docs)
            source = "정부24 DB 원본"
            ai_generated = False
            confidence = 0.95
        else:
            # AI 생성 (fallback)
            raw = _call_llm(
                self.client, self.SYSTEM,
                f"서비스명: {service_name}\n"
                f"신청방법: {service.get('신청방법', '')}\n"
                f"지원대상: {service.get('지원대상', '')}\n"
                f"신청자 프로필: {json.dumps(profile, ensure_ascii=False)}\n\n"
                f"필요한 서류 5~8개를 '번호. 서류명 — 발급처' 형식으로 작성하세요. "
                f"불확실하면 '(확인 필요)'를 붙이세요.",
                max_tokens=400,
            )
            items = [line.strip() for line in raw.split("\n") if line.strip()]
            source = "AI 생성 (정부24 DB 미등록)"
            ai_generated = True
            confidence = 0.65

        return {
            "agent": self.name,
            "service_name": service_name,
            "docs": items,
            "source": source,
            "ai_generated": ai_generated,
            "confidence": confidence,
        }

    @staticmethod
    def _parse_docs(raw: str) -> list:
        """DB 원본 서류 문자열을 항목 리스트로 파싱."""
        items = []
        for seg in re.split(r'[,\n○◦•]+', raw):
            s = seg.strip().strip('·').strip()
            if s and len(s) > 2:
                items.append(s)
        return items[:10]


# ══════════════════════════════════════════════════════════════════
# 4. ProcessRouterAgent
# ══════════════════════════════════════════════════════════════════
class ProcessRouterAgent:
    """
    복합민원을 하위 민원으로 분해하고,
    각 민원의 처리 기관과 순서를 결정한다.
    MCP HUB를 통해 연계할 외부 시스템을 식별한다.
    """

    SYSTEM = (
        "당신은 정부 민원 처리 전문가입니다. "
        "복합 민원을 하위 단계로 분해하고 처리 순서를 설계하세요. "
        "반드시 JSON 형식으로만 응답하세요. 다른 텍스트 없이 JSON만 출력하세요."
    )

    def __init__(self, client: Groq):
        self.client = client
        self.name = "ProcessRouterAgent"

    def run(self, event: str, profile: dict, predefined_steps: list) -> dict:
        """
        predefined_steps: main.py EVENTS 딕셔너리에서 전달된 사전 정의 단계.
        LLM이 프로필에 맞게 우선순위와 주석을 보강한다.
        """
        steps_text = json.dumps(predefined_steps, ensure_ascii=False)
        try:
            raw = _call_llm(
                self.client, self.SYSTEM,
                f"생애이벤트: {event}\n"
                f"신청자 프로필: {json.dumps(profile, ensure_ascii=False)}\n"
                f"사전 정의 단계:\n{steps_text}\n\n"
                f"위 단계를 프로필에 맞게 검토하고, 각 단계에 "
                f"'priority'(1=높음), 'note'(한줄 맞춤 안내)를 추가한 JSON 배열로 반환하세요.",
                max_tokens=800,
            )
            m = re.search(r'\[.*\]', raw, re.DOTALL)
            enriched = json.loads(m.group()) if m else predefined_steps
        except Exception:
            enriched = predefined_steps

        return {
            "agent": self.name,
            "event": event,
            "steps": enriched,
            "total_steps": len(enriched),
            "auto_steps": sum(1 for s in enriched if s.get("auto", False)),
        }


# ══════════════════════════════════════════════════════════════════
# 5. TrustValidatorAgent
# ══════════════════════════════════════════════════════════════════
class TrustValidatorAgent:
    """
    AI 답변의 신뢰도를 검증하고 Confidence Score를 계산한다.
    - DB 근거 여부 확인
    - 환각 가능성 탐지 키워드 스캔
    - Human-in-the-Loop 필요 여부 판단
    - 출처 태그 생성
    """

    # 환각 가능성이 있는 패턴
    HALLUCINATION_PATTERNS = [
        r'최대 \d+만원',
        r'\d{4}년 \d+월 \d+일',
        r'연락처.{0,20}\d{2,4}-\d{3,4}-\d{4}',
        r'www\.[a-zA-Z0-9]+\.go\.kr',
    ]

    def __init__(self, client: Groq):
        self.client = client
        self.name = "TrustValidatorAgent"

    def validate(self, response: str, db_results: list, source_type: str = "RAG") -> dict:
        """
        response    : AI 생성 답변 텍스트
        db_results  : 근거로 사용된 DB 검색 결과 리스트
        source_type : "RAG" | "AI_ONLY" | "DB_DIRECT"
        """
        # 1) 기본 confidence 계산
        base_confidence = {
            "DB_DIRECT": 0.95,
            "RAG": 0.80,
            "AI_ONLY": 0.55,
        }.get(source_type, 0.60)

        # 2) DB 결과 수에 따른 가중치
        db_bonus = min(len(db_results) * 0.03, 0.12)

        # 3) 환각 패턴 페널티
        hallucination_hits = []
        for pattern in self.HALLUCINATION_PATTERNS:
            matches = re.findall(pattern, response)
            if matches:
                hallucination_hits.extend(matches)
        hallucination_penalty = min(len(hallucination_hits) * 0.08, 0.24)

        confidence = round(
            min(max(base_confidence + db_bonus - hallucination_penalty, 0.1), 1.0), 2
        )

        # 4) HITL 필요 여부 (confidence < 0.75 또는 환각 패턴 발견 시)
        needs_hitl = confidence < 0.75 or len(hallucination_hits) > 0

        # 5) 출처 태그
        if db_results:
            source_names = list({r.get("관리기관명", "") for r in db_results[:3] if r.get("관리기관명")})
            source_tag = f"📂 정부24 DB ({', '.join(source_names[:2])})"
        else:
            source_tag = "🤖 AI 생성 (DB 미검색)"

        # 6) 신뢰도 등급
        if confidence >= 0.85:
            trust_level = "HIGH"
            trust_color = "#10B981"
            trust_label = "✅ 높음"
        elif confidence >= 0.70:
            trust_level = "MEDIUM"
            trust_color = "#F59E0B"
            trust_label = "⚠️ 보통"
        else:
            trust_level = "LOW"
            trust_color = "#EF4444"
            trust_label = "❌ 낮음 — 반드시 확인 필요"

        return {
            "agent": self.name,
            "confidence": confidence,
            "trust_level": trust_level,
            "trust_color": trust_color,
            "trust_label": trust_label,
            "needs_hitl": needs_hitl,
            "source_tag": source_tag,
            "hallucination_warnings": hallucination_hits,
            "db_evidence_count": len(db_results),
        }


# ══════════════════════════════════════════════════════════════════
# Orchestrator — 모든 서브에이전트를 조율
# ══════════════════════════════════════════════════════════════════
class OrchestratorAgent:
    """
    멀티에이전트 오케스트레이터.
    사용자 요청을 받아:
      1. IntentClassifier로 의도 파악
      2. ServiceMatcher로 DB 검색
      3. TrustValidator로 신뢰도 검증
      4. 최종 응답 생성 (출처 + 신뢰도 포함)

    ProcessRouter, DocChecker는 main.py에서 직접 호출 가능하도록
    인스턴스를 공개 속성으로 노출.
    """

    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.collection = build_db()

        # 서브에이전트 초기화
        self.intent_classifier  = IntentClassifierAgent(self.client)
        self.service_matcher    = ServiceMatcherAgent(self.client, self.collection)
        self.doc_checker        = DocCheckerAgent(self.client)
        self.process_router     = ProcessRouterAgent(self.client)
        self.trust_validator    = TrustValidatorAgent(self.client)

    def run(self, message: str, profile: dict, history: list) -> dict:
        """
        메인 오케스트레이션 루프.
        반환값:
          - response        : 최종 답변 텍스트
          - intent          : 분류된 의도
          - confidence      : 신뢰도 점수 (0~1)
          - trust_label     : 신뢰도 레이블
          - trust_color     : 신뢰도 색상
          - source_tag      : 출처 태그
          - needs_hitl      : Human-in-the-Loop 필요 여부
          - db_results      : 사용된 DB 검색 결과
          - agents_used     : 사용된 에이전트 목록
          - profile_update  : 프로필 업데이트 (있을 경우)
        """
        agents_used = []

        # ── Step 1: 의도 분류 ────────────────────────────────────
        intent_result = self.intent_classifier.run(message, history)
        agents_used.append(intent_result["agent"])
        intent = intent_result["intent"]
        keywords = intent_result.get("keywords", [])

        # ── Step 2: 서비스 매칭 (의도에 따라 쿼리 조정) ─────────
        region = profile.get("거주지", "")
        situation = profile.get("상황", "")

        if intent in ("benefit_search", "complaint_apply", "doc_check"):
            search_query = " ".join(keywords) if keywords else f"{situation} {message[:50]}"
        else:
            search_query = f"{region} {situation} 혜택"

        match_result = self.service_matcher.run(search_query, profile)
        agents_used.append(match_result["agent"])
        db_results = match_result["results"]

        # ── Step 3: 최종 응답 생성 ──────────────────────────────
        history_text = "\n".join(
            [f"{m['role'].upper()}: {m['content'][:100]}" for m in history[-6:]]
        )
        db_ctx = "\n".join([
            f"[{r['서비스명']}] {r['서비스내용요약'][:80]} (기관: {r['관리기관명']})"
            for r in db_results[:6]
        ])

        response_text = _call_llm(
            self.client,
            (
                "당신은 정부24 AI 통합민원 도우미입니다. "
                "반드시 아래 DB 검색 결과만을 근거로 답변하세요. "
                "DB에 없는 내용은 생성하지 마세요. "
                "불확실한 내용은 '확인 필요'로 표시하세요. "
                "답변은 친절하고 명확하게, 한국어로만 작성하세요."
            ),
            f"사용자 프로필: {json.dumps(profile, ensure_ascii=False)}\n"
            f"이전 대화:\n{history_text}\n\n"
            f"DB 검색 결과:\n{db_ctx}\n\n"
            f"사용자 질문: {message}",
            max_tokens=700,
        )

        # ── Step 4: 신뢰도 검증 ─────────────────────────────────
        source_type = "RAG" if db_results else "AI_ONLY"
        trust_result = self.trust_validator.validate(response_text, db_results, source_type)
        agents_used.append(trust_result["agent"])

        # ── Step 5: 프로필 업데이트 감지 ────────────────────────
        profile_update = {}
        if any(kw in message for kw in ["이사", "전입"]):
            m = re.search(r'(서울|경기|인천|부산|대구|광주|대전|울산|강원|충북|충남|전북|전남|경북|경남|제주|세종)', message)
            if m:
                profile_update["거주지"] = m.group(1)

        return {
            "response": response_text,
            "intent": intent,
            "confidence": trust_result["confidence"],
            "trust_label": trust_result["trust_label"],
            "trust_color": trust_result["trust_color"],
            "needs_hitl": trust_result["needs_hitl"],
            "source_tag": trust_result["source_tag"],
            "hallucination_warnings": trust_result["hallucination_warnings"],
            "db_results": db_results,
            "agents_used": agents_used,
            "profile_update": profile_update,
        }