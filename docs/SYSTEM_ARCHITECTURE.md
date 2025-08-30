# 🏗️ System Architecture Overview

*High-Level Design of The Model Kitchen LLM Performance Lab*

---

## 🎯 Architecture Overview

The Model Kitchen is built with a modular, production-ready architecture that separates concerns and enables easy scaling. The system is designed to handle multiple LLM providers, comprehensive evaluation metrics, and real-time dashboard updates.

---

## 🔄 High-Level System Flow

```mermaid
graph TB
    classDef userInterface fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef dataLayer fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef businessLogic fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px
    classDef externalServices fill:#fff3e0,stroke:#e65100,stroke-width:3px,color:#000000,font-size:16px
    classDef evaluation fill:#fce4ec,stroke:#880e4f,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🎨 User Interface Layer"
        UI[Dash Plotly Dashboard]
        UI --> |User Input| Config[Configuration Panel]
        UI --> |Results Display| Charts[Interactive Charts]
        UI --> |Real-time Updates| Progress[Progress Tracking]
    end

    subgraph "🧠 Business Logic Layer"
        Orchestrator[Extraction Orchestrator]
        Config --> |Benchmark Request| Orchestrator
        Orchestrator --> |Model Selection| LLMClient[Unified LLM Client]
        Orchestrator --> |Image Processing| ImageProc[Image Processor]
    end

    subgraph "🔌 External Services"
        Anthropic[Anthropic Claude API]
        OpenAI[OpenAI GPT API]
        Google[Google Gemini API]
        LLMClient --> |API Calls| Anthropic
        LLMClient --> |API Calls| OpenAI
        LLMClient --> |API Calls| Google
    end

    subgraph "📊 Evaluation Engine"
        Metrics[Traditional Metrics]
        Judge[LLM Judge]
        Composite[Composite Scoring]
        Orchestrator --> |Extracted Text| Metrics
        Orchestrator --> |Extracted Text| Judge
        Metrics --> |Scores| Composite
        Judge --> |Scores| Composite
    end

    subgraph "💾 Data Layer"
        Images[Test Images]
        GroundTruth[Ground Truth Data]
        Results[Benchmark Results]
        Cache[Results Cache]
        Orchestrator --> |Load| Images
        Orchestrator --> |Load| GroundTruth
        Composite --> |Store| Results
        Results --> |Cache| Cache
    end

    subgraph "📈 Results & Visualization"
        DashboardData[Dashboard Data Store]
        RealTimeUpdates[Real-time Updates]
        Charts --> |Display| DashboardData
        Results --> |Update| DashboardData
        DashboardData --> |Refresh| RealTimeUpdates
        RealTimeUpdates --> |Live Updates| Charts
    end

    class UI,Config,Charts,Progress userInterface
    class Images,GroundTruth,Results,Cache dataLayer
    class Orchestrator,LLMClient,ImageProc businessLogic
    class Anthropic,OpenAI,Google externalServices
    class Metrics,Judge,Composite evaluation
```

---

## 🏭 Core Component Architecture

```mermaid
graph LR
    classDef core fill:#e3f2fd,stroke:#0d47a1,stroke-width:3px,color:#000000,font-size:16px
    classDef utils fill:#f1f8e9,stroke:#33691e,stroke-width:3px,color:#000000,font-size:16px
    classDef evaluation fill:#fce4ec,stroke:#880e4f,stroke-width:3px,color:#000000,font-size:16px
    classDef dashboard fill:#fff3e0,stroke:#e65100,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🔧 Core Components"
        Extractor[Extraction Orchestrator]
        LLMClient[Unified LLM Client]
        ImageProc[Image Processor]
        class Extractor,LLMClient,ImageProc core
    end

    subgraph "🛠️ Utility Components"
        ConcurrentMgr[Concurrent Manager]
        PromptUtils[Prompt Utilities]
        SafeGet[Safe Data Access]
        ImageNaming[Image Naming]
        class ConcurrentMgr,PromptUtils,SafeGet,ImageNaming utils
    end

    subgraph "📊 Evaluation Components"
        Metrics[Extraction Metrics]
        Judge[LLM Judge]
        FuzzyMatcher[Fuzzy Matcher]
        class Metrics,Judge,FuzzyMatcher evaluation
    end

    subgraph "🎨 Dashboard Components"
        App[Dash App]
        Callbacks[Callback System]
        Layouts[Layout Components]
        class App,Callbacks,Layouts dashboard
    end

    Extractor --> LLMClient
    Extractor --> ImageProc
    Extractor --> ConcurrentMgr
    Extractor --> Metrics
    Extractor --> Judge
    LLMClient --> PromptUtils
    Metrics --> FuzzyMatcher
    App --> Callbacks
    Callbacks --> Layouts
```

---

## 🔄 Data Flow Architecture

```mermaid
sequenceDiagram
    participant User as 👤 User
    participant UI as 🎨 Dashboard
    participant Orchestrator as 🧠 Orchestrator
    participant LLM as 🤖 LLM APIs
    participant Evaluator as 📊 Evaluator
    participant Storage as 💾 Storage

    User->>UI: Select Models & Images
    UI->>Orchestrator: Create Benchmark Request
    Orchestrator->>Storage: Load Test Images
    Orchestrator->>Storage: Load Ground Truth
    
    loop For Each Model
        Orchestrator->>LLM: Send Image + Prompt
        LLM-->>Orchestrator: Return Extracted Text
        Orchestrator->>Evaluator: Evaluate Results
        Evaluator->>Storage: Store Metrics
        Orchestrator->>UI: Update Progress
    end
    
    Evaluator->>UI: Final Results
    UI->>User: Display Charts & Analysis
    Storage->>UI: Cache Results for Future
```

---

## 🏗️ LLM Provider Integration

```mermaid
graph TB
    classDef interface fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px
    classDef providers fill:#fff3e0,stroke:#e65100,stroke-width:3px,color:#000000,font-size:16px
    classDef models fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🔌 Unified Interface"
        Client[Unified LLM Client]
        class Client interface
    end

    subgraph "🤖 Provider Implementations"
        AnthropicClient[Anthropic Client]
        OpenAIClient[OpenAI Client]
        GoogleClient[Google Client]
        class AnthropicClient,OpenAIClient,GoogleClient providers
    end

    subgraph "📋 Data Models"
        Request[API Request]
        Response[API Response]
        Error[Error Handling]
        class Request,Response,Error models
    end

    Client --> |Route Requests| AnthropicClient
    Client --> |Route Requests| OpenAIClient
    Client --> |Route Requests| GoogleClient
    
    AnthropicClient --> |Handle| Request
    OpenAIClient --> |Handle| Request
    GoogleClient --> |Handle| Request
    
    AnthropicClient --> |Return| Response
    OpenAIClient --> |Return| Response
    GoogleClient --> |Return| Response
    
    AnthropicClient --> |Handle| Error
    OpenAIClient --> |Handle| Error
    GoogleClient --> |Handle| Error
```

---

## 📊 Evaluation Pipeline Architecture

```mermaid
graph LR
    classDef input fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef metrics fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef output fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px

    subgraph "📥 Input Data"
        Extracted[Extracted Text]
        GroundTruth[Ground Truth]
        ImageContext[Image Context]
        class Extracted,GroundTruth,ImageContext input
    end

    subgraph "📊 Metric Calculation"
        ContentAcc[Content Accuracy]
        FuzzyMatch[Fuzzy Match]
        SemanticSim[Semantic Similarity]
        StructuralInt[Structural Integrity]
        TokenMetrics[Token Metrics]
        class ContentAcc,FuzzyMatch,SemanticSim,StructuralInt,TokenMetrics metrics
    end

    subgraph "🤖 AI Judge"
        JudgePrompt[Judge Prompt]
        JudgeResponse[Judge Response]
        JudgeScore[Judge Score]
        class JudgePrompt,JudgeResponse,JudgeScore metrics
    end

    subgraph "📈 Composite Scoring"
        Weights[Weighted Average]
        CompositeScore[Composite Score]
        Rankings[Model Rankings]
        class Weights,CompositeScore,Rankings output
    end

    Extracted --> ContentAcc
    GroundTruth --> ContentAcc
    Extracted --> FuzzyMatch
    GroundTruth --> FuzzyMatch
    Extracted --> SemanticSim
    GroundTruth --> SemanticSim
    Extracted --> StructuralInt
    GroundTruth --> StructuralInt
    Extracted --> TokenMetrics
    GroundTruth --> TokenMetrics
    
    Extracted --> JudgePrompt
    GroundTruth --> JudgePrompt
    ImageContext --> JudgePrompt
    JudgePrompt --> JudgeResponse
    JudgeResponse --> JudgeScore
    
    ContentAcc --> Weights
    FuzzyMatch --> Weights
    SemanticSim --> Weights
    StructuralInt --> Weights
    JudgeScore --> Weights
    Weights --> CompositeScore
    CompositeScore --> Rankings
```

---

## 🎨 Dashboard Architecture

```mermaid
graph TB
    classDef layout fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef callbacks fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef data fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🎨 Layout Components"
        MainLayout[Main Layout]
        CalculatorLayout[Calculator Layout]
        Charts[Chart Components]
        class MainLayout,CalculatorLayout,Charts layout
    end

    subgraph "🔄 Callback System"
        GeneralCallbacks[General Callbacks]
        ChartCallbacks[Chart Callbacks]
        TabCallbacks[Tab Callbacks]
        CalculatorCallbacks[Calculator Callbacks]
        class GeneralCallbacks,ChartCallbacks,TabCallbacks,CalculatorCallbacks callbacks
    end

    subgraph "💾 Data Management"
        GlobalData[Global Data Store]
        ProgressState[Progress State]
        RealTimeUpdates[Real-time Updates]
        class GlobalData,ProgressState,RealTimeUpdates data
    end

    subgraph "📊 Chart Types"
        Rankings[Model Rankings]
        Radar[Metrics Radar]
        Heatmap[Performance Heatmap]
        Scatter[Speed vs Accuracy]
        OCR[OCR Results]
        class Rankings,Radar,Heatmap,Scatter,OCR layout
    end

    MainLayout --> Charts
    CalculatorLayout --> Charts
    
    GeneralCallbacks --> GlobalData
    ChartCallbacks --> GlobalData
    TabCallbacks --> GlobalData
    CalculatorCallbacks --> GlobalData
    
    GlobalData --> ProgressState
    ProgressState --> RealTimeUpdates
    RealTimeUpdates --> Charts
    
    Charts --> Rankings
    Charts --> Radar
    Charts --> Heatmap
    Charts --> Scatter
    Charts --> OCR
```

---

## 🚀 Concurrency & Performance Architecture

```mermaid
graph TB
    classDef control fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef execution fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef monitoring fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🎛️ Concurrency Control"
        Semaphore[Semaphore Manager]
        ThreadPool[Thread Pool]
        RateLimit[Rate Limiting]
        class Semaphore,ThreadPool,RateLimit control
    end

    subgraph "⚡ Execution Engine"
        ParallelExec[Parallel Execution]
        SequentialExec[Sequential Execution]
        BackgroundThread[Background Threading]
        class ParallelExec,SequentialExec,BackgroundThread execution
    end

    subgraph "📊 Progress Monitoring"
        ProgressTracker[Progress Tracker]
        StatusUpdates[Status Updates]
        LiveMetrics[Live Metrics]
        class ProgressTracker,StatusUpdates,LiveMetrics monitoring
    end

    subgraph "🔄 Real-time Updates"
        CallbackSystem[Callback System]
        StateManagement[State Management]
        UIUpdates[UI Updates]
        class CallbackSystem,StateManagement,UIUpdates monitoring
    end

    Semaphore --> ParallelExec
    ThreadPool --> ParallelExec
    RateLimit --> ParallelExec
    
    ParallelExec --> SequentialExec
    SequentialExec --> BackgroundThread
    
    BackgroundThread --> ProgressTracker
    ProgressTracker --> StatusUpdates
    StatusUpdates --> LiveMetrics
    
    LiveMetrics --> CallbackSystem
    CallbackSystem --> StateManagement
    StateManagement --> UIUpdates
```

---

## 🔧 Configuration & Settings Architecture

```mermaid
graph TB
    classDef config fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef models fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef validation fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px

    subgraph "⚙️ Configuration Sources"
        EnvVars[Environment Variables]
        ConfigFiles[Config Files]
        Defaults[Default Values]
        class EnvVars,ConfigFiles,Defaults config
    end

    subgraph "📋 Data Models"
        Settings[Settings Model]
        Models[Models Configuration]
        Dashboard[Dashboard Config]
        class Settings,Models,Dashboard models
    end

    subgraph "✅ Validation & Safety"
        Pydantic[Pydantic Validation]
        TypeHints[Type Hints]
        SafeAccess[Safe Data Access]
        class Pydantic,TypeHints,SafeAccess validation
    end

    subgraph "🔐 Security & Access"
        APIKeys[API Key Management]
        RateLimits[Rate Limiting]
        ErrorHandling[Error Handling]
        class APIKeys,RateLimits,ErrorHandling validation
    end

    EnvVars --> Settings
    ConfigFiles --> Settings
    Defaults --> Settings
    
    Settings --> Models
    Settings --> Dashboard
    
    Models --> Pydantic
    Dashboard --> Pydantic
    
    Pydantic --> TypeHints
    TypeHints --> SafeAccess
    
    SafeAccess --> APIKeys
    SafeAccess --> RateLimits
    SafeAccess --> ErrorHandling
```

---

## 🎯 Key Architectural Benefits

### 1. **Modular Design**
- **Separation of Concerns:** Each component has a single responsibility
- **Easy Testing:** Components can be tested independently
- **Simple Maintenance:** Changes to one component don't affect others

### 2. **Scalability**
- **Horizontal Scaling:** Add more workers for parallel processing
- **Provider Agnostic:** Easy to add new LLM providers
- **Configurable Concurrency:** Adjust based on API rate limits

### 3. **Production Ready**
- **Error Handling:** Comprehensive error recovery and logging
- **Rate Limiting:** Respects API provider limits
- **Caching:** Stores results for offline analysis
- **Monitoring:** Real-time progress tracking and metrics

### 4. **Developer Experience**
- **Type Safety:** Full Pydantic validation and type hints
- **Clear APIs:** Well-defined interfaces between components
- **Documentation:** Comprehensive docstrings and examples
- **Testing:** Built-in test framework and fixtures

---

## 🚀 Deployment Architecture

```mermaid
graph TB
    classDef deployment fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#000000,font-size:16px
    classDef infrastructure fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#000000,font-size:16px
    classDef monitoring fill:#e8f5e8,stroke:#1b5e20,stroke-width:3px,color:#000000,font-size:16px

    subgraph "🖥️ Application Layer"
        WebApp[Dash Web Application]
        API[API Endpoints]
        Background[Background Workers]
        class WebApp,API,Background deployment
    end

    subgraph "🏗️ Infrastructure"
        LoadBalancer[Load Balancer]
        WebServers[Web Servers]
        WorkerPool[Worker Pool]
        Database[Database/Redis]
        class LoadBalancer,WebServers,WorkerPool,Database infrastructure
    end

    subgraph "📊 Monitoring & Logging"
        Logging[Structured Logging]
        Metrics[Metrics Collection]
        Alerts[Alerting System]
        class Logging,Metrics,Alerts monitoring
    end

    subgraph "🔐 Security & Access"
        Auth[Authentication]
        RateLimit[Rate Limiting]
        SSL[SSL/TLS]
        class Auth,RateLimit,SSL infrastructure
    end

    LoadBalancer --> WebServers
    WebServers --> WebApp
    WebServers --> API
    WebServers --> Background
    
    Background --> WorkerPool
    WorkerPool --> Database
    
    WebApp --> Logging
    API --> Logging
    Background --> Logging
    
    Logging --> Metrics
    Metrics --> Alerts
    
    WebApp --> Auth
    API --> Auth
    Auth --> RateLimit
    RateLimit --> SSL
```

---

## 💡 Architecture Decisions & Trade-offs

### 1. **Synchronous vs Asynchronous**
- **Choice:** Hybrid approach with async LLM calls and sync UI updates
- **Reason:** Dash doesn't fully support async, but we need async for API calls
- **Trade-off:** More complex but better performance

### 2. **In-Memory vs Database Storage**
- **Choice:** In-memory with optional persistence
- **Reason:** Faster access for real-time dashboard updates
- **Trade-off:** Data lost on restart, but simpler architecture

### 3. **Single vs Multi-Threading**
- **Choice:** Multi-threading with semaphore control
- **Reason:** Balance between performance and API rate limits
- **Trade-off:** More complex but better resource utilization

### 4. **Monolithic vs Microservices**
- **Choice:** Monolithic with clear module boundaries
- **Reason:** Simpler deployment and debugging for this use case
- **Trade-off:** Less scalable but easier to maintain

---

*This architecture provides a solid foundation for benchmarking LLM performance while maintaining flexibility for future enhancements and scaling.*
