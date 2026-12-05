# First contributions

Each task has a clear starting point and a way to know it is done. Link your PR to a tracking issue if one exists.

| Task | Start here | Done when |
| --- | --- | --- |
| **Document the demo expected results** · docs | [README demo](../README.md#try-it-in-30-seconds) and [sample files](../data/samples/compare) | Add a small table of prompts, expected source files and why a distractor is not authoritative. |
| **Extract DOCX tables** · Python | [Document loader](../src/document_loader.py) | A synthetic DOCX with a table can be indexed and its unique cell text retrieved. Include a regression test and keep paragraph extraction working. |
| **Add a harder retrieval fixture** · testing | [Evaluation script](../scripts/evaluate_retrieval.py) and [evaluation tests](../tests/test_evaluation.py) | Add one synthetic case with a clearly described expected source and a plausible distractor. Explain how the result affects retrieval metrics without claiming answer accuracy. |

Before opening a PR, follow the [contributor guide](../CONTRIBUTING.md). You can [propose another improvement](https://github.com/Dharunmd/rag-document-chatbot/issues/new?template=feature_request.md) or [browse current issues](https://github.com/Dharunmd/rag-document-chatbot/issues).
