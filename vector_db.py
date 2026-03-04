"""
혜택레이더 검색 엔진 v2
- 전체 20,487건 인덱싱 (청년 편향 제거)
- 맞춤검색 태그 기반 정밀 필터링
- 구비서류 / 문의처 / 중복불가 컬럼 포함
"""
import pandas as pd
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import os

DATA_PATH = "./data_20487.xlsx"
CACHE_PATH = "./search_cache_v2.pkl"

_df = None
_vectorizer = None
_matrix = None

# 프로필 상황 → 맞춤검색 태그 매핑
SITUATION_TAG_MAP = {
    "중·고등학생":           ["개인특성-고등학생", "개인특성-중학생"],
    "대학 입학 예정 (고3)":  ["개인특성-고등학생", "성별 및 생애주기-청소년(13~18)"],
    "대학 재학 중":          ["개인특성-대학생/대학원생", "성별 및 생애주기-청년(19~29)"],
    "군 복무 중 / 입대 예정":["성별 및 생애주기-청년(19~29)", "개인특성-해당사항없음"],
    "복학 / 졸업 준비 중":   ["개인특성-대학생/대학원생", "개인특성-구직자/실업자"],
    "취업 준비 중 (무직)":   ["개인특성-구직자/실업자", "성별 및 생애주기-청년(19~29)"],
    "직장인 (재직 중)":      ["개인특성-근로자/직장인", "성별 및 생애주기-중년(30~49)"],
    "자영업 / 프리랜서":     ["개인특성-근로자/직장인"],
    "육아 중":               ["개인특성-출산/입양", "개인특성-임신부", "가구특성-다자녀가구"],
    "은퇴 / 노인":           ["성별 및 생애주기-노년기(65~)", "성별 및 생애주기-장년(50~64)"],
}

INCOME_TAG_MAP = {
    "없음 (학생/무직)":  "소득재산 경제상황-0 ~ 50",
    "100만원 미만":      "소득재산 경제상황-0 ~ 50",
    "100~200만원":       "소득재산 경제상황-51 ~ 75",
    "200~300만원":       "소득재산 경제상황-76 ~ 100",
    "300만원 이상":      "소득재산 경제상황-101 ~ 200",
}

HOUSEHOLD_TAG_MAP = {
    "1인 가구":        "가구특성-1인가구",
    "배우자·자녀와 함께": "가구특성-다자녀가구",
    "한부모":          "가구특성-한부모가정/조손가정",
}


def build_db(api_key=None, force_rebuild=False):
    global _df, _vectorizer, _matrix

    if not force_rebuild and os.path.exists(CACHE_PATH):
        print("캐시 로드 중...")
        with open(CACHE_PATH, "rb") as f:
            _df, _vectorizer, _matrix = pickle.load(f)
        print(f"캐시 로드 완료 ({len(_df)}건)")
        return "loaded"

    print("전체 20,487건 로드 중...")
    df = pd.read_excel(DATA_PATH).fillna("")
    _df = df.reset_index(drop=True)

    # TF-IDF — 더 많은 컬럼 포함
    texts = _df.apply(lambda r: " ".join([
        str(r.get("서비스명", "")),
        str(r.get("서비스내용요약", "")),
        str(r.get("지원대상_통합", "")),
        str(r.get("자격요건", "")),
        str(r.get("서비스목적", ""))[:200],
        str(r.get("맞춤검색", ""))[:300],
        str(r.get("서비스내용분류", "")),
        str(r.get("검색용_통합텍스트", ""))[:400],
    ]), axis=1).tolist()

    print("TF-IDF 인덱싱 중...")
    _vectorizer = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
    _matrix = _vectorizer.fit_transform(texts)

    with open(CACHE_PATH, "wb") as f:
        pickle.dump((_df, _vectorizer, _matrix), f)
    print(f"인덱싱 완료 ({len(_df)}건) + 캐시 저장")
    return "loaded"


def _profile_to_tags(profile: dict) -> list:
    """프로필 → 맞춤검색 태그 리스트"""
    tags = []
    sit = profile.get("상황", "")
    tags += SITUATION_TAG_MAP.get(sit, [])
    income_tag = INCOME_TAG_MAP.get(profile.get("소득", ""), "")
    if income_tag:
        tags.append(income_tag)
    household_tag = HOUSEHOLD_TAG_MAP.get(profile.get("가구", ""), "")
    if household_tag:
        tags.append(household_tag)
    return tags


def _tag_score(row_tags: str, target_tags: list) -> float:
    """태그 매칭 점수 (0~1)"""
    if not target_tags or not row_tags:
        return 0.0
    matched = sum(1 for t in target_tags if t in row_tags)
    return matched / len(target_tags)


def search(collection, query: str, n_results: int = 8,
           profile: dict = None, region: str = "") -> list:
    """
    TF-IDF + 태그 정밀 필터 + 지역 필터 통합 검색
    """
    global _df, _vectorizer, _matrix
    if _df is None:
        return []

    # TF-IDF 점수
    q_vec = _vectorizer.transform([query])
    tfidf_scores = cosine_similarity(q_vec, _matrix).flatten()

    # 태그 점수 계산
    profile_tags = _profile_to_tags(profile) if profile else []
    tag_scores = _df["맞춤검색"].apply(
        lambda x: _tag_score(str(x), profile_tags)
    ).values if profile_tags else [0.0] * len(_df)

    # 지역 점수
    def region_score(row):
        if not region:
            return 0.0
        r_text = str(row.get("관리기관명","")) + str(row.get("서비스내용요약","")) + str(row.get("지원대상_통합","")) + str(row.get("서비스대상지역",""))
        if region in r_text:
            return 0.3
        if "전국" in r_text or "전 국민" in r_text:
            return 0.1
        # 다른 지역명이 명시되어 있으면 페널티
        other_regions = ["서울","경기","인천","부산","대구","광주","대전","울산",
                         "강원","충북","충남","전북","전남","경북","경남","제주","세종"]
        for o in other_regions:
            if o != region and o in r_text:
                return -0.2
        return 0.05

    region_scores = _df.apply(region_score, axis=1).values

    # 통합 점수 (TF-IDF 60% + 태그 25% + 지역 15%)
    import numpy as np
    combined = (tfidf_scores * 0.6 +
                tag_scores * 0.25 +
                region_scores * 0.15)

    top_idx = combined.argsort()[::-1][:n_results * 3]

    results = []
    seen = set()
    for i in top_idx:
        if combined[i] < 0.01:
            continue
        row = _df.iloc[i]
        name = str(row.get("서비스명", ""))
        if name in seen:
            continue
        seen.add(name)

        # 구비서류 파싱
        raw_docs = str(row.get("구비서류", ""))
        parsed_docs = ""
        if "제출해야 하는 서류" in raw_docs and "해당없음" not in raw_docs[:50]:
            m = re.search(r'제출해야 하는 서류[>\n\s]*(.*?)(?:<|$)',
                          raw_docs, re.DOTALL)
            if m:
                parsed_docs = m.group(1).strip()[:300]

        results.append({
            "서비스명":       name[:200],
            "관리기관명":     str(row.get("관리기관명", ""))[:100],
            "서비스내용요약": str(row.get("서비스내용요약", ""))[:300],
            "안내페이지":     str(row.get("안내페이지", ""))[:300],
            "신청방법":       str(row.get("신청방법", ""))[:200],
            "신청시기":       str(row.get("신청시기", ""))[:100],
            "지원형태":       str(row.get("지원형태", ""))[:100],
            "지원대상":       str(row.get("지원대상_통합", ""))[:300],
            "자격요건":       str(row.get("자격요건", ""))[:300],
            "구비서류":       parsed_docs,
            "문의처":         str(row.get("문의처", ""))[:200],
            "중복불가서비스": str(row.get("중복불가서비스", ""))[:300],
            "서비스분류":     str(row.get("서비스내용분류", ""))[:50],
            "수수료":         str(row.get("수수료", ""))[:50],
            "_score":         round(float(combined[i]), 3),
            "_tfidf":         round(float(tfidf_scores[i]), 3),
            "_tag":           round(float(tag_scores[i] if hasattr(tag_scores, '__len__') else 0), 3),
        })

        if len(results) >= n_results:
            break

    return results


def check_conflicts(service_names: list) -> list:
    """
    여러 서비스를 동시 신청할 때 중복 불가 충돌 감지
    반환: [(서비스A, 서비스B, 충돌내용), ...]
    """
    global _df
    if _df is None:
        return []

    conflicts = []
    for name in service_names:
        row = _df[_df["서비스명"].str.contains(name[:10], na=False)]
        if row.empty:
            continue
        conflict_text = str(row.iloc[0].get("중복불가서비스", ""))
        if len(conflict_text) > 5:
            for other_name in service_names:
                if other_name != name and any(
                    k in conflict_text for k in [other_name[:6]]
                ):
                    conflicts.append((name, other_name, conflict_text[:100]))
    return conflicts