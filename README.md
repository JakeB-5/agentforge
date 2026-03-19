# AgentForge

AI 에이전트 오케스트레이션 플랫폼 — 에이전트를 생성, 실행, 모니터링하는 SaaS

## 개요

AgentForge는 개발자가 AI 에이전트를 쉽게 만들고, 실행하고, 관리할 수 있는 플랫폼입니다.

### 주요 기능

- **에이전트 생성 & 관리** — 시스템 프롬프트, 모델, 파라미터를 설정하여 에이전트 정의
- **다중 LLM 지원** — OpenAI (GPT-4o), Anthropic (Claude) 모델 지원
- **에이전트 실행** — API 또는 대시보드에서 에이전트 실행, 결과 확인
- **실행 이력 & 옵저버빌리티** — 모든 실행의 입출력, 토큰 사용량, 소요 시간, 비용 추적
- **워크스페이스** — 팀/프로젝트 단위로 에이전트와 API 키 격리
- **REST API** — 모든 기능을 API로 프로그래밍 방식 접근 가능
- **Demo 모드** — API 키 없이도 시뮬레이션 에이전트 실행 가능

## 기술 스택

| 레이어 | 기술 |
|--------|------|
| Frontend | Next.js 14 (App Router), Tailwind CSS, TypeScript |
| Backend | FastAPI, SQLAlchemy 2.0 (async), Pydantic |
| Database | PostgreSQL 16, Redis 7 |
| Infra | Docker Compose |
| Auth | JWT (python-jose) |

## 빠른 시작

### Docker Compose (권장)

```bash
cp .env.example .env
# .env에 OPENAI_API_KEY 또는 ANTHROPIC_API_KEY 설정 (선택사항)

docker compose up -d
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### 로컬 개발

**Backend:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# PostgreSQL & Redis가 실행 중이어야 합니다
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

### 테스트

```bash
cd backend
.venv/bin/python -m pytest tests/ -v
```

## API 엔드포인트

| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/v1/auth/signup` | 회원가입 |
| POST | `/api/v1/auth/login` | 로그인 |
| GET | `/api/v1/auth/me` | 현재 사용자 정보 |
| GET | `/api/v1/workspaces` | 워크스페이스 목록 |
| POST | `/api/v1/workspaces` | 워크스페이스 생성 |
| GET | `/api/v1/workspaces/:id/agents` | 에이전트 목록 |
| POST | `/api/v1/workspaces/:id/agents` | 에이전트 생성 |
| GET | `/api/v1/workspaces/:id/agents/:aid` | 에이전트 상세 |
| PATCH | `/api/v1/workspaces/:id/agents/:aid` | 에이전트 수정 |
| DELETE | `/api/v1/workspaces/:id/agents/:aid` | 에이전트 삭제 |
| POST | `/api/v1/workspaces/:id/agents/:aid/runs` | 에이전트 실행 |
| GET | `/api/v1/workspaces/:id/agents/:aid/runs` | 실행 이력 |
| GET | `/api/v1/workspaces/:id/agents/:aid/runs/:rid` | 실행 상세 |

## 프로젝트 구조

```
any20/
├── backend/              # FastAPI 백엔드
│   ├── app/
│   │   ├── api/          # API 라우트 (auth, agents, workspaces)
│   │   ├── core/         # 설정, DB, 보안
│   │   ├── models/       # SQLAlchemy ORM 모델
│   │   ├── schemas/      # Pydantic 요청/응답 스키마
│   │   └── services/     # 비즈니스 로직 (에이전트 실행 엔진)
│   └── tests/
├── frontend/             # Next.js 프론트엔드
│   └── src/
│       ├── app/          # App Router 페이지
│       ├── components/   # React 컴포넌트
│       └── lib/          # API 클라이언트, 유틸리티
├── docker-compose.yml
└── .env.example
```

## 시장 배경

AI 에이전트 시장은 2025년 $7.84B에서 2030년 $52.62B으로 성장 예상 (CAGR 46.3%). AgentForge는 에이전트 개발-배포-모니터링 사이의 갭을 메우는 통합 플랫폼을 목표로 합니다.

## 라이선스

MIT
