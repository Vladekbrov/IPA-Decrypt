import SwiftUI
import UIKit
import UniformTypeIdentifiers

/// Present UIKit directly, outside SwiftUI's fileImporter presentation path.
/// Import mode gives the app a local copy without modifying the provider's file.
struct NativeDocumentPicker: UIViewControllerRepresentable {
    var completion: (URL?) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(completion: completion) }
    func makeUIViewController(context: Context) -> Host {
        // IPA and .bin files may have only a generic provider type. Validate the
        // extension and contents after selection instead of excluding such files.
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.data], asCopy: true)
        picker.allowsMultipleSelection = false
        picker.shouldShowFileExtensions = true
        picker.delegate = context.coordinator
        return Host(picker: picker, coordinator: context.coordinator)
    }
    func updateUIViewController(_ controller: Host, context: Context) {
        context.coordinator.completion = completion
    }

    // The picker dismisses itself before delivering its selection on some iOS
    // versions. Keep a separate host alive so SwiftUI's onDismiss runs only
    // after the delegate has stored the selected file.
    final class Host: UIViewController {
        private let picker: UIDocumentPickerViewController
        private let coordinator: Coordinator
        private var presentedPicker = false
        init(picker: UIDocumentPickerViewController, coordinator: Coordinator) {
            self.picker = picker; self.coordinator = coordinator
            super.init(nibName: nil, bundle: nil)
        }
        required init?(coder: NSCoder) { fatalError("init(coder:) is unavailable") }
        override func viewDidLoad() { super.viewDidLoad(); view.backgroundColor = .systemBackground }
        override func viewDidAppear(_ animated: Bool) {
            super.viewDidAppear(animated)
            guard !presentedPicker else { return }
            presentedPicker = true
            picker.modalPresentationStyle = .fullScreen
            present(picker, animated: false)
        }
    }

    final class Coordinator: NSObject, UIDocumentPickerDelegate {
        var completion: (URL?) -> Void
        private var finished = false
        init(completion: @escaping (URL?) -> Void) { self.completion = completion }
        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            finish(urls.first)
        }
        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { finish(nil) }
        private func finish(_ url: URL?) {
            guard !finished else { return }
            finished = true
            completion(url)
        }
    }
}

private final class DocumentPickerResult: ObservableObject {
    var selectedFile: URL?
}

private struct NativeFileImport: ViewModifier {
    @Binding var isPresented: Bool
    let completion: (URL?) -> Void
    @StateObject private var result = DocumentPickerResult()

    func body(content: Content) -> some View {
        content.fullScreenCover(isPresented: $isPresented, onDismiss: {
            let file = result.selectedFile
            result.selectedFile = nil
            completion(file)
        }) {
            NativeDocumentPicker { file in
                result.selectedFile = file
                isPresented = false
            }.ignoresSafeArea()
        }
        .onChange(of: isPresented) { presented in if presented { result.selectedFile = nil } }
    }
}

extension View {
    func nativeFileImporter(isPresented: Binding<Bool>, completion: @escaping (URL?) -> Void) -> some View {
        modifier(NativeFileImport(isPresented: isPresented, completion: completion))
    }
}
