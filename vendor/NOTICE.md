# Third-party attribution

Vendored source definitions are unmodified official protobuf files; their original copyright and
Apache-2.0 headers are retained in each file. Copies of the licenses accompany this directory.

- DeepMind Technologies Limited: android_env a11y protobuf definitions at commit
  f1f51b4897e8a000bb352784e5350521666140db, https://github.com/google-deepmind/android_env.
- The TensorFlow Authors / Google: example.proto and feature.proto, TensorFlow v2.20.0,
  https://github.com/tensorflow/tensorflow.

Generated Python bindings use a private package namespace; Python import paths are locally rewritten.
Original proto schemas are unchanged. No TensorFlow runtime or Android emulator is bundled.
Label Studio / label-studio-sdk are dependencies, credited to HumanSignal / Heartex under Apache-2.0.
AndroidControl data is separate CC BY 4.0 material, not covered by the code license; see docs/upstream_references.md.
