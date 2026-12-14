# NAI Multi-Character Detailer / 멀티 캐릭터 디테일러 / マルチキャラクターディテーラー

Find **NAI Multi-Character Detailer** (`NAIMultiCharacterDetailer`) under `RS_NovelAI_API`. By default, it detects regions, matches character prompts and inpaints eligible regions with NovelAI. [Face close-up I2I](#face-close-up-i2i) generates separate portraits. **There is no preview-only switch.** The original three outputs keep their positions. The fourth output is `close_up` (IMAGE).

**Quality cannot be guaranteed as the number of processed regions increases.**

## In-node panel / 노드 내부 패널 / ノード内パネル

The multi-character detailer groups settings into five tabs: **Correction**, **Regions & masks**, **Character matching**, **Generation**, and **Save & results**. Correction keeps strength, seed and region limits together. Generation contains context inheritance and sampling controls; Save & results includes the request delay, autosave format, last successful request and execution notices. Connected settings show their source instead of a competing editor. For selective inheritance, enable **Override selected** and check the replacement beside each field. Tabs change the view; the original workflow values, widget order and connections remain intact. The legacy `show_advanced` value remains accepted but is replaced visually by the tabs.

**한국어:** **보정 / 영역·마스크 / 캐릭터 매칭 / 생성 설정 / 저장·결과** 탭으로 나눴습니다. 첫 화면에는 변경 강도·시드·최대 처리 영역을 모았습니다. 컨텍스트에서 가져오는 값은 출처를 표시하고, **선택 항목만 변경 → 직접 변경**을 켠 값만 입력할 수 있습니다. 연결된 입력은 연결 쪽에서 설정합니다. 저장·결과에서 요청 전 대기와 저장 형식을 바꾸고 실제 마지막 요청 설정·실행 안내를 확인하세요. 탭 전환은 입력값을 지우지 않으며, 기존 워크플로의 값·입력 순서·연결을 유지합니다. 예전 `show_advanced` 값은 계속 읽지만 화면에서는 탭으로 대체합니다. 접혀 있는 탭의 값도 실행에 적용됩니다.

**日本語:** **補正 / 領域・マスク / キャラクター照合 / 生成設定 / 保存・結果**の5タブに整理しました。継承項目には取得元を表示し、**選択項目のみ変更 → 手動変更**を有効にした項目を編集できます。保存・結果では待機時間・保存形式と、最後に成功したリクエスト・実行通知を確認できます。タブを切り替えても値は保持され、元のワークフローの入力順と接続を維持します。非表示のタブの値も実行に適用されます。

## Selective context settings

Available in **2.9.0**. Connect context from **NAI Load Image**, T2I or I2I. The image loader restores validated settings from PNG/WebP; see [metadata reuse and restoration limits](image-metadata.md#connect-the-recovered-context).

**2.9.0**부터 사용할 수 있습니다. **NAI 이미지 불러오기**, T2I 또는 I2I의 컨텍스트 출력을 연결하세요. 이미지 로더는 PNG·WebP에서 확인 가능한 설정을 복원합니다. [연결 방법과 복원 제한](image-metadata.md#복원한-컨텍스트-연결하기)을 확인하세요.

**2.9.0**から利用できます。**NAI画像を読み込む**、T2IまたはI2Iのコンテキスト出力を接続してください。画像ローダーはPNG・WebPから検証済みの設定を復元します。[接続方法と復元の制限](image-metadata.md#日本語)を確認してください。

**English:** On **NAI Image Generator (T2I)**, **NAI Img2Img** and **NAI Multi-Character Detailer**, keep `use_context_settings` ON and set `context_mode` to `override_selected`. Turn on only the `override_*` switches you need, then edit the revealed values. For example, enable `override_steps` and `override_cfg_scale` to change steps/CFG while retaining the original prompts, characters and model. Unchecked fields inherit from context. `inherit_all` restores full inheritance without erasing manual values; context OFF or disconnected uses manual settings. Seeds, dimensions, strength, references and Anlas protection remain local in every mode.

You can replace the common prompt, common negative, model, sampler, steps, CFG, scheduler, CFG rescale, Brownian preference, Variety Boost, or the complete character list. A character-list replacement includes its negatives and positions; with no `characterPrompts` connection it **clears all inherited characters**. Empty text, 0 and OFF are valid replacements. Existing model restrictions still apply: Medium uses its fixed steps/sampler/UC/CFG rescale, and unsupported character/model combinations fail before a request. T2I/I2I's output context records the effective generated settings. For masked correction, the detailer's autosave retains the incoming whole-image context and records changed inpainting settings in the per-region history.

**한국어:** **NAI 이미지 생성(T2I)·NAI Img2Img·NAI 멀티 캐릭터 디테일러**에서 **컨텍스트 설정 사용 ON → 컨텍스트 파라미터 ‘선택 항목만 변경’**을 고르세요. 바꿀 항목의 **직접 변경** 스위치만 켜고 펼쳐진 값을 수정하면 됩니다. 예를 들어 스텝·CFG만 켜면 프롬프트·캐릭터·모델은 그대로 이어받습니다. 체크를 끄거나 ‘전체 컨텍스트 사용’으로 돌아가도 직접 입력값은 보관됩니다. 컨텍스트 OFF 또는 연결 해제 시에는 수동 설정을 사용합니다. 시드·크기·강도·참조 이미지·Anlas 보호는 항상 각 노드에서 설정합니다.

공통 프롬프트·네거티브·모델·샘플러·스텝·CFG·스케줄러·CFG 리스케일·브라운 운동·다양성 강화·캐릭터 목록을 각각 바꿀 수 있습니다. **캐릭터 목록 교체는 네거티브·좌표를 포함한 전체 교체**이며, 입력 연결이 없으면 기존 캐릭터를 모두 비웁니다. 빈 문장·0·OFF도 실제 변경값입니다. Medium 고정값과 모델별 지원 제한은 계속 적용됩니다. T2I/I2I는 변경 후 실제 적용값을 다음 컨텍스트로 보내며, 마스크 보정 시 디테일러 자동 저장은 들어온 원본 전체 컨텍스트를 유지하고 변경된 보정값을 영역별 이력에 기록합니다.

**日本語:** **NAI画像生成（T2I）・NAI Img2Img・NAI マルチキャラクターディテーラー**でコンテキスト使用をオンにし、コンテキストのパラメーターを **「選択項目のみ変更」** にします。変更したい項目の手動変更スイッチだけをオンにして、表示された値を編集してください。ステップとCFGだけを選ぶと、プロンプト・キャラクター・モデルは継承されます。「全項目を継承」に戻しても手動値は保持されます。コンテキストをオフまたは切断すると手動設定を使います。シード・サイズ・強度・参照画像・Anlas保護は常に各ノードで設定します。

共通プロンプト・ネガティブ・モデル・サンプラー・ステップ・CFG・スケジューラー・CFGリスケール・ブラウン運動・多様性強化・キャラクター一覧を個別に変更できます。一覧の置換はネガティブと座標も含み、**入力が未接続なら継承したキャラクターをすべて消去**します。空文字・0・OFFも変更値として扱います。Mediumの固定値とモデル別の制限は適用されます。T2I/I2Iは実際に適用した値を次のコンテキストに渡します。マスク補正時のディテーラーの自動保存は入力した画像全体のコンテキストを保持し、補正に使った値を領域ごとの履歴に記録します。

## English

1. Install ComfyUI-Impact-Pack and ComfyUI-Impact-Subpack for detectors, plus the optional tagger dependencies described in the repository README for character matching. Restart ComfyUI and refresh the page after updating.
2. Connect **NAI Detection Combine Loader → detectors** on **NAI Multi-Character Detailer**. The default face SEGM model downloads on first execution if missing; filename, percentage and received size appear on the loader. Selection alone does not download it.
3. Connect both `image` and `nai_context` from **T2I → I2I → detailer**. Connect character prompts to T2I once and a tagger to the detailer. Multiple characters in context require a tagger: it selects the original prompt and never adds inferred tags to the request.
4. Adjust strength, seed, maximum regions and Anlas protection on the detailer. Each stage keeps its own seed. Execute to correct, then inspect the resulting mask and report for edited/skipped regions. Ambiguous character matches are skipped.

**Context ON/OFF selects inherited/manual settings for both modes.** Context carries effective common/character positive and negative prompts, model, sampler, steps, CFG, scheduler, CFG Rescale, Brownian and Variety settings, including Medium/Opus normalization. Size, strength, noise, detection/matching/masks/crops, Anlas protection, timers and saving remain local. Vibe/Precise images require separate connections.

**Bypass I2I** to forward both image and context directly from T2I. Keep both wires connected. Bypass omits the I2I request; Mute is different. IMAGE remains output slot 0 for older workflows.

Up to **22 character prompts / 64 regions**, default **5 regions**. These are configuration limits, not an accuracy guarantee. When changing five characters to three, reduce `character_count` and update the common prompt (`5girls` → `3girls`, `five women` → `three women`). Hidden slots retain editable text but are excluded from requests/context. `max_regions` controls correction regions, not the generated number of people.

### Face close-up I2I

Load the [example workflow](../examples/multi-character-detailer/NAI_face_close_up.json) and select your own image or [01-base.png](../examples/four-character-v5-wd/01-base.png) in **Load Image**. The example enables the highest-confidence mode, strength 0.35 and Anlas protection. Running it sends the selected crop to NovelAI.

Select a face SEGM or BBOX model in the combine loader. In **Correction → Face close-up I2I** (`close_up_mode`), choose how to handle faces that pass `bbox_threshold`.

- `off` (default) keeps masked inpainting on the source image.
- `highest_confidence` selects one face from all valid detections before WD14 matching. The highest detector confidence wins, with ties going to the leftmost face.
- `all` considers faces from left to right up to `max_regions` (default 5). Both close-up modes skip ambiguous matches. If the highest-confidence face is ambiguous, the node skips it without trying the next face.

**Each accepted face uses one NovelAI request.** Close-ups ignore `detail_mode` and mask settings.

- **Anlas protection on** (`limit_opus_free=True`, default) redraws the full crop rectangle with [Focused Inpainting](https://docs.novelai.net/en/image/inpaint/). The source crop must be smaller than the original. You can enlarge the output to 1024 px per side. Steps are capped at 28, `noise` is ignored and Vibe/Precise Reference are blocked. The node checks active Opus status and the V5 allowance for V5 requests. A failed check stops generation without switching to ordinary img2img.
- **Protection off** uses ordinary img2img and **may cost Anlas**.

In **Crop & size**, increase `crop_factor` to include more surroundings. Both `close_up_width` and `close_up_height` default to 1024 px in 64 px increments. Try `strength=0.35` for a gentler edit (default 0.55). Ordinary img2img defaults to `noise=0`. By default, `close_up_refine_prompt=True` adds `close-up, face focus` and filters group and out-of-frame tags from the positive prompt.

Connect **`close_up` → Preview Image** to see the IMAGE batch. Autosaves go to `NAI_autosave/close_up/`. When the mode is off or no portrait is generated, the node blocks the fourth output. In close-up mode, `image` returns the original and `mask_visualization` is blank. The `matching_report` distinguishes the detector's `detector_confidence` from the tagger's character match `score`.

### Detector selection

| Selection | Used for correction |
|---|---|
| SEGM selected | Native SEGM mask; BBOX/SAM download, loading and inference are skipped. |
| SEGM OFF, BBOX selected, SAM OFF | BBOX rectangle |
| SEGM OFF, BBOX + SAM selected | SAM mask inside detected BBOX |
| SEGM and BBOX OFF | Explained error; SAM or auxiliary eye detection alone cannot define primary regions. |

OFF models never download or load. The three selectors stay visible and retain their values. To correct eyes as the main target, select an eye model in the main SEGM/BBOX selector; the optional eye BBOX is auxiliary.

| Target | Catalog SEGM | Catalog BBOX |
|---|---|---|
| Face | Anzhc Face v2 / v4 | YOLOv8 n / n_v2 / s / m |
| Eye | Anzhc Eyes HD | eye YOLOv8 n / s |
| Clothing | DeepFashion2 | — |
| Hand | — | hand YOLOv8 n / s |
| Exposed skin | skin YOLOv8 | — |
| Whole person | person YOLOv8 n / s / m | — |
| Head / hair | Anzhc HeadHair | — |

Additional weights appear from registered folders, including subfolders: normally `models/ultralytics/segm`, `models/ultralytics/bbox`, `models/sams`. Refresh the model list/page. SAM uses locally installed ViT weights. Skin detection is not whole-person detection. The default face model is about 6.6 MiB, pinned and SHA-256 verified; interrupted downloads discard temporary files, and existing weights are reused. Sources: [Anzhc](https://huggingface.co/Anzhc/Anzhcs_YOLOs), [Bingsu](https://huggingface.co/Bingsu/adetailer), [eye detectors](https://huggingface.co/killjoyelite/anime-eye-yolov8).

Defaults: fill enclosed holes and small notches, dilate by **8 original-image pixels**, then feather inside the mask by **8 pixels**. Repair limits avoid blindly filling large occluded regions. Advanced controls change each operation independently. Folding them does not disable their settings.

### Existing test workflows and examples

On workflow load, test node IDs migrate to the stable names. The old `preview_only` widget and links into that removed input are removed; later settings and remaining connections are preserved. Custom titles stay intact. Old API graphs retain deprecated compatibility aliases, but their preview flag no longer suppresses correction.

**Loading does not execute. Running a migrated workflow now corrects the image**, subject to saved Anlas protection and matching checks. Strict protection allows only validated Focused Inpainting crops and blocks other potentially paid edits. Review it before queuing. The original Face Detailer nodes retain their existing behavior.

- [T2I → I2I → detailer](../examples/multi-character-detailer/NAI_context_normal.json)
- [T2I → bypassed I2I → detailer](../examples/multi-character-detailer/NAI_context_I2I_bypass.json)

Examples have **Anlas protection enabled**: I2I stops at the guard until allowed on that node; the detailer permits only validated Focused Inpainting crops under strict protection. They are not detection-only previews; upstream T2I can execute. Five character prompts and independent fixed seeds are included.

## 한국어

**기본 모드에서는 감지 → 캐릭터 매칭 → NAI 보정까지 진행합니다. 미리보기만 실행은 없습니다.** 결과 이미지·마스크·매칭 보고서로 결과와 건너뛴 사유를 확인하세요. **처리수가 많을수록 품질을 보장하지 못합니다.**

1. 감지에는 Impact Pack/Subpack, 여러 캐릭터 매칭에는 태거 의존성이 필요합니다.
2. **NAI 감지 모델 콤바인 로더 → NAI 멀티 캐릭터 디테일러**로 연결하세요. 기본 얼굴 SEGM은 없으면 최초 실행 시 다운로드하며 파일명·퍼센트·받은 용량을 표시합니다.
3. **T2I 이미지 + NAI 컨텍스트 → I2I → 디테일러**를 모두 연결하세요. 캐릭터는 T2I에 한 번만 연결하고, 디테일러에는 태거를 연결합니다.
4. 시드·강도·처리 개수·Anlas 보호는 각 노드에서 설정합니다. 컨텍스트를 꺼도 직접 입력값으로 보정합니다. Vibe/Precise 이미지는 필요한 단계에 따로 연결합니다.
5. I2I를 **바이패스**하면 이미지와 컨텍스트가 T2I에서 직접 전달됩니다. 두 선을 모두 연결하세요. Mute는 다릅니다.

SEGM 선택 시 BBOX·SAM은 다운로드·로드·추론을 건너뜁니다. SEGM OFF에서는 BBOX 단독 또는 BBOX+SAM을 사용합니다. OFF 모델은 불러오지 않습니다. 얼굴·눈·옷·손·피부·머리카락·인물 전체 모델을 선택하거나 기존 모델 폴더에 파일을 추가하고 목록을 새로고침하세요. 눈을 주 대상으로 보정할 때는 주 SEGM/BBOX 목록에서 눈 모델을 선택합니다.

홀·요철 채우기 → 8픽셀 확장 → 경계 부드러움이 기본입니다. 다른 탭으로 옮겨도 설정값은 적용됩니다. 캐릭터 최대 22명·영역 최대 64개, 기본 5개입니다. 인원을 줄이면 캐릭터 개수와 **공통 프롬프트의 인원 표현도 함께** 바꾸세요. 숨긴 슬롯은 저장만 되고 요청에서는 제외됩니다.

시험 워크플로를 열면 이름과 삭제된 미리보기 입력을 이전합니다. 시드·Anlas 보호 등 뒤의 값과 나머지 연결을 유지합니다. **불러오기만으로 실행되지는 않지만, 실행하면 실제 보정합니다.** 예제는 Anlas 보호가 켜져 있으므로 I2I/보정 전에 해당 노드에서 확인하세요. 기존 페이스 디테일러 동작은 유지합니다.

### 얼굴 클로즈업 I2I

[예제 워크플로](../examples/multi-character-detailer/NAI_face_close_up.json)를 열고 **이미지 불러오기**에서 원하는 이미지나 [01-base.png](../examples/four-character-v5-wd/01-base.png)를 선택하세요. 예제에는 검출 신뢰도 최고 1명, 강도 0.35, Anlas 보호 켜짐을 적용했습니다. 실행하면 선택한 크롭을 NovelAI에 전송합니다.

콤바인 로더에서 얼굴 SEGM 또는 BBOX 모델을 선택하고 **보정 → 얼굴 클로즈업 I2I**(`close_up_mode`)를 설정하세요.

- `off`(기본값)는 기존 마스크 보정을 유지합니다.
- `highest_confidence`는 WD14 매칭 전에 `bbox_threshold`를 통과한 모든 유효한 얼굴 중 검출 신뢰도가 가장 높은 한 명을 고릅니다. 동점이면 왼쪽 얼굴을 우선합니다.
- `all`은 왼쪽부터 `max_regions`개(기본 5개)까지 처리합니다. 두 모드 모두 매칭이 불확실하면 건너뜁니다. 한 명만 선택한 경우 매칭에 실패해도 다음 후보를 시도하지 않습니다.

**매칭을 통과한 얼굴마다 NovelAI에 한 번씩 요청합니다.** 클로즈업에서는 `detail_mode`와 마스크 설정을 사용하지 않습니다.

- **Anlas 보호 켜짐**(`limit_opus_free=True`, 기본값)에서는 [Focused Inpainting](https://docs.novelai.net/en/image/inpaint/)으로 잘라낸 사각형 전체를 다시 그립니다. 크롭은 원본보다 작아야 하며 출력은 가로·세로 각각 최대 1024픽셀까지 키울 수 있습니다. 28스텝을 넘으면 28로 낮춥니다. `noise`는 무시하고 Vibe/Precise Reference는 차단합니다. Opus 구독 상태와 V5 사용 시 남은 할당량을 확인합니다. 조건을 충족하지 못하면 일반 img2img로 전환하지 않고 중단합니다.
- **보호를 끄면** 일반 img2img를 사용하며 **Anlas가 소모될 수 있습니다.**

**크롭·출력 크기**에서 `crop_factor`를 높이면 주변이 더 넓게 들어옵니다. `close_up_width`와 `close_up_height`는 기본 1024×1024이며 64픽셀씩 조절합니다. 원본에 가깝게 유지하려면 강도를 기본값 0.55에서 `strength=0.35`로 낮춰 보세요. 일반 img2img의 노이즈 기본값은 `noise=0`입니다. 기본으로 켜진 `close_up_refine_prompt`는 긍정 프롬프트 앞에 `close-up, face focus`를 붙이고 단체 구도나 크롭 밖 대상을 지시하는 태그를 정리합니다.

**네 번째 `close_up` 출력을 이미지 미리보기에 연결**하면 얼굴별 IMAGE 배치를 볼 수 있습니다. 자동 저장 위치는 `NAI_autosave/close_up/`입니다. 클로즈업을 끄거나 생성 결과가 없으면 이 출력은 차단됩니다. 클로즈업 모드에서 `image`는 원본, `mask_visualization`은 빈 마스크입니다. `matching_report`의 `detector_confidence`는 검출 신뢰도이며 `score`는 태거의 캐릭터 매칭 점수입니다.

## 日本語

**既定では検出 → キャラクター照合 → NAI補正を行います。「プレビューのみ」はありません。** 結果画像・マスク・照合レポートを出力します。**処理領域数が増えるほど品質は保証できません。**

1. 検出にはImpact Pack/Subpack、複数キャラクターの照合にはタガーの依存関係が必要です。
2. **NAI検出モデル結合ローダー → NAIマルチキャラクターディテーラー**へ接続します。既定の顔SEGMがなければ初回実行でダウンロードし、ファイル名・進捗率・受信量を表示します。
3. **T2I画像 + NAIコンテキスト → I2I → ディテーラー**を接続します。キャラクターはT2Iへ1回、タガーはディテーラーへ接続します。
4. シード・強度・処理数・Anlas保護は各ノードで設定します。コンテキストOFFでも手動値で補正します。Vibe/Precise画像は必要な段階に別途接続します。
5. I2Iを**Bypass**にすると画像とコンテキストがT2Iから直接渡ります。両方の接続が必要です。Muteは異なる動作です。

SEGM選択時はBBOX/SAMのダウンロード・ロード・推論を省略します。SEGM OFFではBBOX単独かBBOX+SAMを使います。OFFモデルはロードしません。顔・目・服・手・肌・髪・人物全体を選べます。追加モデルは既存フォルダーに置き、一覧を更新してください。目を主対象にする場合は主SEGM/BBOX欄で目モデルを選びます。

既定は穴・凹み補修 → 8ピクセル拡張 → 境界のぼかしです。折りたたんだ設定も有効です。最大22キャラクター・64領域、既定5領域。人数を減らすときはキャラクター数と**共通プロンプトの人数表現も**変更します。非表示スロットは保存されますがリクエストには含みません。

試験版の名前と削除されたプレビュー入力は読み込み時に移行し、シード・Anlas保護などの値と残りの接続を維持します。**読み込みだけでは実行しませんが、実行時は実際に補正します。** サンプルはAnlas保護が有効です。I2I・補正の前に該当ノードで確認してください。従来のFace Detailerは既存動作を維持します。

### 顔のクローズアップI2I

[サンプルワークフロー](../examples/multi-character-detailer/NAI_face_close_up.json) を開き、**画像を読み込む** で手元の画像または [01-base.png](../examples/four-character-v5-wd/01-base.png) を選びます。サンプルでは検出信頼度が最高の1人を選び、強度を0.35、Anlas保護をオンに設定しています。実行すると選択した切り抜きをNovelAIに送信します。

結合ローダーで顔のSEGMまたはBBOXモデルを選び、**補正 → 顔のクローズアップI2I**（`close_up_mode`）を設定します。

- `off`（既定）は従来のマスク補正を行います。
- `highest_confidence` はWD14照合の前に、`bbox_threshold` を満たす有効な顔すべてから検出信頼度が最高の1人を選びます。同点なら左側の顔を優先します。
- `all` は左から順に `max_regions` 件（既定5件）まで処理します。どちらのモードも照合が曖昧な顔をスキップします。最高信頼度の顔が曖昧な場合も次点の顔には切り替えません。

**照合を通過した顔ごとにNovelAIへ1回リクエストします。** クローズアップでは `detail_mode` とマスク設定は適用されません。

- **Anlas保護オン**（`limit_opus_free=True`、既定）では [Focused Inpainting](https://docs.novelai.net/en/image/inpaint/) で切り抜いた矩形全体を描き直します。切り抜き範囲は元画像より小さくする必要があります。出力は縦横それぞれ最大1024pxまで拡大できます。28ステップを超えると28に制限されます。`noise` は無視され、VibeとPrecise Referenceはブロックされます。Opusの契約状況と、V5使用時は残りの利用枠も確認します。条件を満たさない場合は通常のimg2imgに切り替えずに停止します。
- **保護オフ**では通常のimg2imgを使うため、**Anlasを消費する場合があります。**

**クロップと出力サイズ**で `crop_factor` を上げると周囲を広く含めます。`close_up_width` と `close_up_height` は既定で1024×1024、64px単位で調整できます。元画像に近づけたい場合は強度を既定の0.55から `strength=0.35` に下げてみてください。通常のimg2imgでは `noise=0` が既定です。`close_up_refine_prompt`（既定オン）はポジティブプロンプトの先頭に `close-up, face focus` を追加し、集合写真や画面外の対象を指定するタグを整理します。

**第4出力の `close_up` を画像プレビューに接続**すると、顔ごとのIMAGEバッチを確認できます。自動保存先は `NAI_autosave/close_up/` です。オフの場合や生成結果がない場合はこの出力がブロックされます。クローズアップ時の `image` は元画像、`mask_visualization` は空のマスクです。`matching_report` の `detector_confidence` は検出信頼度、`score` はタガーのキャラクター照合スコアです。
