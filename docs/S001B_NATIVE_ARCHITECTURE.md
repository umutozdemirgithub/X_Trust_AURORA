# S001-B01 Native architecture

Status: RUNNING; implementation and acceptance pending.

Target: Windows x64, Python 3.11, PySide6 Qt Quick/QML, no Streamlit. Proposed dependency versions must be resolved and locked on Windows before acceptance.

UI renders state and dispatches commands through an application bridge. Scientific services remain outside QML. Long-running jobs use asynchronous workers; no blocking scientific calls on the GUI thread. Job state, validity and approval remain separate. G03–G07 remain locked until their scientific validators exist.

R02 remains OPEN: worker process separation alone is not an OS security boundary. B07 must define and test filesystem permissions, process identity and IPC authorization. No isolation PASS until Windows evidence exists.

Acceptance: clean launch, navigation, cancellation, DPI and theme checks, regression, packaging and recovery evidence. Second physical PC restore and outstanding evidence hashes remain pending.
