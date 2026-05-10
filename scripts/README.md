# scripts/ — 개발/테스트/배포 자동화 스크립트 설계

## 1. 역할 정의

`scripts/`는 개발자가 반복적으로 수행하는 명령을 자동화한다.

목표:

- 로컬 실행 단순화
- DB 초기화 자동화
- 테스트 실행 통합
- 배포 명령 표준화
- seed 데이터 생성

---

## 2. 폴더 구조

```text
scripts/
├─ dev/
│  ├─ start-all.sh
│  ├─ start-backend.sh
│  ├─ start-pii.sh
│  ├─ start-agent.sh
│  └─ stop-all.sh
├─ db/
│  ├─ reset-local-db.sh
│  ├─ migrate.sh
│  └─ seed-test-data.sh
├─ test/
│  ├─ test-backend.sh
│  ├─ test-pii.sh
│  ├─ test-agent.sh
│  └─ test-all.sh
└─ deploy/
   ├─ deploy-dev.sh
   └─ deploy-prod.sh
```

---

## 3. dev 스크립트

## 3.1 start-all.sh

역할:

- docker-compose local 실행
- backend 실행
- pii-service 실행
- agent-runtime 실행
- frontend-admin 실행

예상 명령:

```bash
#!/usr/bin/env bash
set -e

docker compose -f infra/compose/docker-compose.local.yml up -d postgres redis chroma

(cd pii-service && uv run uvicorn app.main:app --host 0.0.0.0 --port 8001) &
(cd agent-runtime && uv run uvicorn app.main:app --host 0.0.0.0 --port 8002) &
(cd backend && ./gradlew bootRun) &
(cd frontend-admin && npm run dev) &
```

---

## 4. DB 스크립트

## 4.1 reset-local-db.sh

역할:

- local DB drop/create
- migration 재실행
- test tenant 생성

주의:

- 운영 환경에서 실행 방지 장치 필요

## 4.2 seed-test-data.sh

생성 데이터:

- test tenant
- test API Key
- 기본 FAQ 문서
- 샘플 conversation
- 샘플 billing balance

---

## 5. test 스크립트

## 5.1 test-backend.sh

- Gradle test
- integration test
- repository test
- API contract test

## 5.2 test-pii.sh

- phone/email/rrn/card recognizer test
- masking pipeline test
- no raw logging test

## 5.3 test-agent.sh

- triage output schema test
- RAG retriever test
- grounding checker test
- handoff summary test

## 5.4 test-all.sh

전체 테스트 실행.

---

## 6. 배포 스크립트

## 6.1 deploy-dev.sh

- Docker build
- dev registry push
- dev server deploy

## 6.2 deploy-prod.sh

운영 배포는 자동 실행보다 승인 기반 권장.

절차:

```text
1. staging 테스트 통과
2. migration dry-run
3. 이미지 빌드
4. 배포 승인
5. rolling deploy
6. health check
7. rollback 준비
```

---

## 7. 중요 주의사항

- `.env`를 출력하지 않는다.
- 운영 DB reset 스크립트 금지.
- deploy-prod는 수동 승인 필요.
- seed 데이터에는 실제 개인정보를 넣지 않는다.
- 테스트용 개인정보는 synthetic data만 사용한다.

---

## 8. 완료 기준

```text
1. start-all.sh 하나로 로컬 개발 환경을 실행할 수 있다.
2. reset-local-db.sh로 테스트 DB를 초기화할 수 있다.
3. test-all.sh로 backend/pii/agent 테스트를 한 번에 실행할 수 있다.
4. seed-test-data.sh로 테스트 tenant와 FAQ를 생성할 수 있다.
```
