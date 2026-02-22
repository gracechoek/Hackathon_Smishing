# trainer.py
import torch
from torch.optim import AdamW
import json
import os
import random

class SmishingTrainer:
    def __init__(self, detector):
        self.detector = detector
        self.model = detector.model
        self.tokenizer = detector.tokenizer
        # [통합] 즉각적인 반응을 위해 학습률을 약간 높게 설정 (5e-5)
        self.optimizer = AdamW(self.model.parameters(), lr=5e-5)

    def train_on_vulnerabilities(self, data_path="data/vulnerabilities.json"):
        """
        Detector를 통과해버린(공격 성공) 데이터셋만 골라 학습하여 방어력을 강화합니다.
        (데모 효과를 위해 Target Probability에 도달할 때까지 반복 학습합니다.)
        """
        if not os.path.exists(data_path):
            print(f"[!] 취약점 데이터셋을 찾을 수 없습니다: {data_path}")
            return

        with open(data_path, "r", encoding="utf-8") as f:
            vulnerabilities = json.load(f)

        if not vulnerabilities:
            print("[!] 새로운 취약점 데이터가 없어 학습을 건너뜁니다.")
            return

        print(f"[*] 총 {len(vulnerabilities)}개의 탐지 취약점 발견. 모델 강화 학습 시작...")
        
        self.model.train()
        
        # [통합] 목표 신뢰도는 높게(0.95), 하지만 과적합 방지를 위해 최대 스텝은 적절히(15) 설정
        TARGET_CONFIDENCE = 0.95
        MAX_STEPS = 15
        
        # 안정적인 학습을 위한 정상 데이터 샘플 (필요 시 로드, 여기서는 생략 가능)
        ham_samples = [
            "안녕하세요, 오늘 회의 시간 변경 안내드립니다.",
            "택배가 경비실에 보관되었습니다. 찾아가세요.",
            "주말에 시간 괜찮으시면 점심 같이 해요.",
            "문의하신 상품에 대한 답변이 등록되었습니다."
        ]

        for item in vulnerabilities:
            text = item.get('generated_message', item.get('attack_message', ""))
            if not text: continue
            
            clean_text = self.detector.preprocess(text)
            print(f"[*] '{text[:20]}...'에 대한 집중 학습 시작")
            
            for step in range(MAX_STEPS):
                self.optimizer.zero_grad()
                
                # 1. 스미싱 데이터 학습 (Label: 1)
                inputs = self.tokenizer(clean_text, return_tensors="pt", truncation=True, padding=True).to(self.detector.device)
                label = torch.tensor([1]).to(self.detector.device)
                outputs = self.model(**inputs, labels=label)
                loss_spam = outputs.loss
                
                # 2. 일반 문장 망각 방지 (Ham 데이터 학습, Label: 0)
                h_text = random.choice(ham_samples)
                h_inputs = self.tokenizer(h_text, return_tensors="pt", truncation=True, padding=True).to(self.detector.device)
                h_label = torch.tensor([0]).to(self.detector.device)
                h_outputs = self.model(**h_inputs, labels=h_label)
                loss_ham = h_outputs.loss

                # Total Loss 계산 (정상 데이터 비중을 두어 모델 붕괴 방지)
                total_loss = loss_spam + (loss_ham * 0.5)
                total_loss.backward()
                self.optimizer.step()

                # 현재 확률 확인 (평가용)
                with torch.no_grad():
                    probs = torch.softmax(self.model(**inputs).logits, dim=1)
                    smishing_prob = probs[0][1].item()
                
                if smishing_prob >= TARGET_CONFIDENCE:
                    print(f"    -> [Success] Step {step}: 확률 {smishing_prob:.4f} 도달! (목표 달성)")
                    break
                
                if step % 5 == 0:
                    print(f"    -> [Step {step}] Prob({smishing_prob:.4f}) / Loss({total_loss.item():.4f}) - 학습 진행 중...")

        # 학습된 가중치 저장
        self.save_model()

    def save_model(self):
        save_path = "models/smishing_detector_model.pth"
        # 디렉토리가 없으면 생성
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        torch.save(self.model.state_dict(), save_path)
        print(f"[*] 모델 진화 완료. '{save_path}'에 업데이트되었습니다.")