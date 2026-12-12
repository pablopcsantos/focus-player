# MSIX: pending publication prerequisites
The package identity must come from the Microsoft Partner Center reservation.
Do not publish with placeholder identity. Prepare app assets, stage the executable,
libVLC runtime and plugins, and audit every included component's license.
Build with Windows SDK makeappx and validate using Windows App Certification Kit.
The CI job builds the EXE only; it does not yet create a signed MSIX.
A Windows runner tagged windows, x64, cmake is required.
