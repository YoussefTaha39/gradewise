# Attribution

| Asset | Source | Licence |
|---|---|---|
| 9 rigged characters and 16 motion clips in `public/models/` | [Microsoft Rocketbox Avatar Library](https://github.com/microsoft/Microsoft-Rocketbox) | MIT, see `public/models/LICENSE-Microsoft-Rocketbox.txt` |
| Besley, Atkinson Hyperlegible Next, Kalam, Gochi Hand | the GradeWise repository, `app/static/fonts/` | SIL Open Font License, see `public/fonts/*-LICENSE.txt` |
| Logos of the tools in `src/content/icons.json` | [Simple Icons](https://simpleicons.org) | CC0. The logos are trademarks of their owners and only name the tools that the project uses |
| `repo-*.webp` | the GradeWise repository, `docs/assets/` | GradeWise team |
| `app-*.webp` | screenshots of the GradeWise website running locally with its demo exam. Its labels were replayed from `results/07_samples.csv` | GradeWise team |
| GradeWise logo | the GradeWise repository, `app/static/logo.svg` | GradeWise team |
| Classroom, furniture, papers, charts, textures | made in code for this project | GradeWise team |
| Music and sound effects | generated in the browser by `src/core/AudioManager.js` | GradeWise team, no recordings used |

Values in `public/lab/` were measured with these models and data. None of the models is included.

| Source | Used for | Licence |
|---|---|---|
| spaCy `en_core_web_md` and `en_core_web_trf` ([Explosion](https://github.com/explosion/spacy-models)), which contains RoBERTa-base | word vectors, attention and layer values | MIT |
| [Universal Sentence Encoder](https://www.kaggle.com/models/google/universal-sentence-encoder) | one sentence similarity | Apache 2.0 |
| [docTR](https://github.com/mindee/doctr) `db_resnet50` | heat map and word boxes | Apache 2.0 |
| SciEntsBank (SemEval 2013, task 7) | TF-IDF weights and label counts | see the data section of the GradeWise repository |

The characters were converted from FBX to GLB, their textures were reduced to 512 or 1024 pixels, and the clips were shortened and made to loop.

| Library | Licence |
|---|---|
| [three.js](https://threejs.org), including the Draco decoder | MIT, Apache 2.0 |
| [GSAP](https://gsap.com) | [Standard “no charge” licence](https://gsap.com/standard-license) |
| [postprocessing](https://github.com/pmndrs/postprocessing) | Zlib |
| [Vite](https://vite.dev) | MIT |

Rocketbox asks research work to cite: Gonzalez-Franco et al. (2020), *The Rocketbox library and the utility of freely available rigged avatars*, Frontiers in Virtual Reality, [doi:10.3389/frvir.2020.561558](https://doi.org/10.3389/frvir.2020.561558).

This presentation was built with Claude, an AI assistant from Anthropic.
