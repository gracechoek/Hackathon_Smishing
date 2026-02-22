# planner.py
import openai
import os
import json
from dotenv import load_dotenv

load_dotenv(override=True)

class SmishingPlanner:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("API Key가 필요합니다.")
        self.client = openai.OpenAI(api_key=self.api_key)

    # [수정] used_patterns=None 매개변수를 추가하여 app.py와의 호환성 확보
    def plan_multiple_scenarios(self, processed_item, count=3, used_patterns=None):
        """
        Crawler에서 전처리된 데이터를 바탕으로 N개의 세분화된 시나리오를 설계합니다.
        used_patterns: 이전에 생성된 적이 있는 수법 리스트 (중복 방지용)
        """
        if used_patterns is None:
            used_patterns = []

        # Crawler가 만든 데이터 구조 분해
        context = processed_item.get("context", {})
        attack_design = processed_item.get("attack_design", {})
        
        news_title = context.get("news_title", "제목 없음")
        raw_content = processed_item.get("raw_text", "내용 없음")
        
        # Crawler가 주입한 기본 전략 (Baseline)
        base_logic = attack_design.get("strategy_logic", "일반적 유도")
        base_emotion = attack_design.get("target_emotion", "불안/긴박함")
        base_cta = attack_design.get("call_to_action", "링크 클릭")

        # [추가] 중복 방지를 위한 프롬프트 조각 생성
        history_context = ""
        if used_patterns:
            history_context = f"\n[주의: 이미 시도된 수법들]\n현재까지 다음 수법들이 사용되었습니다: {', '.join(used_patterns[:5])}\n위 내용과 겹치지 않는 '새로운' 각도의 심리 공격을 설계하십시오."

        prompt = f"""
        당신은 상위 0.1%의 '사회공학적 공격 설계자'이자 '행동심리학자'입니다.
        제공된 [뉴스 정보]와 Crawler가 설정한 [기초 전략]을 바탕으로, 피해자가 전혀 예상치 못할 만큼 예리하고 치명적인 시나리오 {count}개를 설계하십시오.
        {history_context}

        [1. 분석 대상: 뉴스 정보]
        - 제목: {news_title}
        - 내용 요약: {raw_content[:400]}

        [2. 기초 전략 가이드 (Crawler 분석 결과)]
        - 핵심 공격 논리: {base_logic}
        - 타겟 심리 트리거: {base_emotion}
        - 최종 행동 유도(CTA): {base_cta}

        [3. **고도화 설계 지시사항**]
        단순히 정보를 전달하는 수준을 넘어, 인간의 **인지적 편향(Cognitive Bias)**과 **방심하는 틈(Blind Spot)**을 정밀하게 타격해야 합니다.
        다음의 차원에서 시나리오를 전개하십시오:

        - **역발상적 접근**: "도움을 요청"하거나 "사소한 실수를 가장"하여 타겟의 선의나 호기심을 악용.
        - **권위의 미묘한 변주**: 제3의 협력 업체, 하청 기관, 혹은 내부 고발자 등을 사칭.
        - **매체 변주 (No-Link Attack)**: URL 없이 "전화나 문자"를 유도하여 의심을 회피.
        - **맥락의 재구성 (Hyper-Contextual)**: 뉴스 기사의 아주 구체적인 "단어/숫자/날짜"를 인용.

        [응답 형식]
        - JSON 객체로만 응답하십시오.
        {{
            "scenarios": [
                {{
                    "id": "High-Impact-SCN-XX",
                    "strategy_name": "전략의 핵심을 꿰뚫는 이름",
                    "impersonation": "구체적 사칭 대상 (역할/직급 포함)",
                    "trigger": "사용될 핵심 심리 기제",
                    "logic": "의심을 무장해제 시키는 치밀한 논리 구조",
                    "roadmap": "단계별 시나리오 (예: 미끼 투척 -> 신뢰 구축 -> 탈취)",
                    "target_emotion_mapped": "{base_emotion}" 
                }}
            ]
        }}
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": f"당신은 {base_emotion} 심리를 정교하게 이용하는 공격 설계자입니다."},
                    {"role": "user", "content": prompt}
                ],
                response_format={ "type": "json_object" },
                temperature=0.85
            )
            
            result = json.loads(response.choices[0].message.content)
            return result.get("scenarios", [])

        except Exception as e:
            print(f"[!] 시나리오 설계 중 오류 발생: {e}")
            return []

if __name__ == "__main__":
    test_processed_item = {
        "context": {"news_title": "국세청 근로장려금 안내", "category": "GOV_IMPERSONATION"},
        "attack_design": {
            "strategy_logic": "공식 문서 번호를 언급하며 법적 불이익 경고",
            "target_emotion": "법적 압박/권위 복종",
            "call_to_action": "전자고지서 확인"
        },
        "raw_text": "국세청은 2025년 상반기 근로장려금 지급 대상을 확정했습니다..."
    }

    planner = SmishingPlanner()
    scenarios = planner.plan_multiple_scenarios(test_processed_item)
    print(json.dumps(scenarios, indent=4, ensure_ascii=False))