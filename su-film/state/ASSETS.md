# 내려받아야 하는 자료

저장소에는 직접 만든 것만 들어 있습니다. 아래 자료는 같은 이름으로 다시 내려받으면 됩니다. 작업 폴더는 `restore.sh`가 만드는 `S=/tmp/claude-0/s/673020358756/scratchpad`입니다.

## Poly Haven (사진 재질·하늘·소품)

재질 `python -I scripts/ph_tex.py tex 4k <이름…>` → `assets/polyhaven/tex/`

`aerial_grass_rock` `aerial_ground_rock` `brown_mud_03` `brown_mud_dry` `brown_mud_leaves_01` `brown_mud_rocks_01` `brown_planks_09` `burned_ground_01` `caban` `dirt` `dirt_aerial_02` `dirt_aerial_03` `excavated_soil_wall` `farm_soil` `hessian_230` `hessian_380` `japanese_cedar_planks` `muddy_tracks` `rough_linen` `rough_wood` `stony_dirt_path` `weathered_brown_planks` `withered_grass` `wood_planks_dirt`

하늘 `python -I scripts/ph_tex.py hdr 8k <이름…>` (1k 파일은 시험용) → `assets/polyhaven/hdri/`

`autumn_field_puresky_1k` `autumn_field_puresky_8k` `belfast_sunset_puresky_1k` `belfast_sunset_puresky_8k` `citrus_orchard_road_puresky_1k` `dry_hay_field_1k` `evening_road_01_puresky_1k` `evening_road_01_puresky_8k` `farm_field_puresky_1k` `farm_sunset_1k` `grasslands_sunset_1k` `harvest_1k` `harvest_8k` `hay_bales_1k` `hilly_terrain_01_puresky_1k` `industrial_sunset_puresky_1k` `industrial_sunset_puresky_8k` `kloofendal_overcast_puresky_1k` `kloofendal_overcast_puresky_8k` `kloppenheim_06_puresky_1k` `kloppenheim_06_puresky_8k` `mud_road_puresky_1k` `overcast_soil_puresky_1k` `table_mountain_1_puresky_1k` `the_sky_is_on_fire_1k`

소품 `python -I scripts/ph_model.py 2k <이름…>` → `assets/polyhaven/models/`

`Lantern_01` `SchoolDesk_01` `alarm_clock_01` `ammo_box` `bark_debris_01` `bolt_action_rifle_7_62` `book_encyclopedia_set_01` `boulder_01` `dead_tree_trunk` `dead_tree_trunk_02` `decorative_book_set_01` `desk_lamp_arm_01` `dry_branches_medium_01` `grass_medium_01` `grass_medium_02` `metal_jerrycan_green` `moon_rock_01` `moon_rock_02` `moon_rock_03` `moon_rock_04` `moon_rock_05` `moon_rock_06` `moon_rock_07` `namaqualand_rocks_01` `namaqualand_stones_01` `old_military_crate` `potted_plant_01` `rock_07` `rock_09` `root_cluster_01` `root_cluster_02` `rubber_boots` `rusted_spade_01` `single_root` `standing_picture_frame_01` `stick_grenade` `stone_01` `tree_small_02` `tree_stump_01` `tree_stump_02` `vintage_oil_lamp` `wooden_bucket_02` `wooden_crate_02` `wooden_ladder` `wooden_ladder_02` `wooden_military_crate`

## Objaverse (스캔·소품)

`object-paths.json.gz`(색인)를 `assets/objaverse/`에 받은 뒤 `python scripts/ov.py -d <번호…>`

- `010dc4f0a73a48e7a53598c6f24fe9cf`
- `04c818c79b6548e0aad6b41e34a6ada1` 철모 "M1-helmet" (Ara_my45yt)
- `07c4a89f45824a52b6c6055b615b11e6`
- `11852b109f7242aeaa13a04d2c7a2834`
- `1be4bb0f8c05423abdccb50b779de6e6` M1 개런드 (Sky_Hunter)
- `1e566a00de9241a99c21182dd325156e` 1차 대전 수통 (Mad_Lobster_Workshop)
- `2a8cc88406b54f9cada2792def385c8b` 군화 "Carhartt Construction Boot" (inciprocal)
- `2b4e4303a4ec42f69c3c91c16ea72828`
- `40f791e5bb8b469d8c196255f9198068` 손 "Hand Nadia" (3dscanservice)
- `4373c37a0dde401facb10973a7935d15` 손 "Hand Gesture1" (Nol22)
- `4dac51f2da3642d1b66838eac3126cdd` 소총 후보
- `4fc2802865594cb699e1eca8026eef7e`
- `6d99aa43705c44bcadde799b9a617d1c`
- `707feb70c00044e3a6079efcf8a8760b`
- `752cf7c1ff0444ba8a9920f6ca2f57b1`
- `76a39bd60163451497c794afe979f8b2`
- `77de7400397f4b68ac17c10c0062b4cc`
- `83007bb686a5402ba1eddde87229b8d3`
- `868f3470bcc546f3b187ebcfb41432c0` 수통 "Canteen" (d2609779322)
- `8b784e121c1a49b69ae55130f420c5ec`
- `8cda4370170746d393aa311a7c080c50` 모래주머니 (Evanz)
- `8d639aed01a94c8bb6e8cb58070a71f3` 소총 (rookieray)
- `919432066c6b408483b54b83ca099e8a`
- `987a48d8fb064f3cbde99bd4a5c97d46` 소총 (Jeyhun1985)
- `ae7ceaca7615424a91f0bd9a29ffc3d7`
- `af1878eba1a94ef3ae44d67d43fb6f3e`
- `bb89dfa7ec13478e85645497dfeafdcd` 배낭 "Old Soviet Backpack" (twilightfox)
- `c225c5e9ace0499690809858330ffbd0` 철조망 "Barbed Wire V2" (daftvid)
- `c40d358a515e4c66a506e5d8d6530e8e`
- `d52f04c39ca34426acea6d5c9c767bba`
- `d69478f0c5334e189e98f99e84bbe3e6`
- `d71343bba2704bfab8ab024bd4b41732`
- `d82e4c3ee3664af288ea38a7e01390de`
- `d9506d9a318e4c56ac3d8ab273bd2540` 군화 "Harrison Work Boot" (inciprocal)
- `e1a4c79a1c5e49bc830746be10dbe1c6` 모래주머니 (Evanz)
- `e1d87e3b11604a31b5936d71a2b3c36a` 손 "Hand" (Diana Liu)
- `ef1c28c8cb874a3085a489d0a88bc7c5` "US Soldier WW2 - 3d Printable" (Andywoodhead)
- `f0e9d1b62f2f40718d0c0361267a81d4`
- `f3bf62b0e9194cdf9a78b334d40f39c7` 철조망 "Barbed-wire Fence" (Xan San)
- `f42dd67e3f224bd29e9ba83ddb5cbc7c` 소총 후보
- `fda46140e38747f3b69d4ad08f039c94` 손 "Human hand with peel 3d" (peel-3d.com)

## 몸·얼굴

- 몸과 얼굴 모형: `github.com/google/gnm` (작업에 쓴 커밋 `69a73d4`)과 그 모형 파일 `gnm_body.npz`, `gnm_head.npz`, `gnm_openxr_head.npz` → `/home/user/google/gnm`, `assets/gnm/raw/`
- 머리 스캔 "Infinite, 3D Head Scan by Lee Perry-Smith": three.js 저장소 `examples/models/gltf/LeePerrySmith/` → `assets/lps/`
- 피부색의 바탕이 된 얼굴 열 개의 평균: `github.com/facebookresearch/ava-256` (정면 사진 텍스처, `work/ava/`)
- 얼굴 인식 모형: MediaPipe `face_landmarker`, `hand_landmarker`, `pose_landmarker_heavy` → `assets/mp/`

피부 지도 다시 굽기(실제 얼굴 자료에서 나온 것이라 공개 저장소에는 올리지 않았습니다. 한 명에 몇 분 걸립니다):

```
python su-film/src/realskin.py north $S/actors/north/maps 4096 '{"tone":[0.345,0.190,0.119]}'
python su-film/src/realskin.py south $S/actors/south/maps 4096 '{"tone":[0.385,0.216,0.138],"seed":9,"beard":0.0,"lipc":[0.80,0.60,0.68],"relief":0.95}'
```

## 움직임

- CMU 동작 기록 (`github.com/una-dinosauria/cmu-mocap`, bvh) → `assets/mocap/bvh/`: `01_02` `104_13` `104_35` `105_10` `105_13` `105_16` `105_18` `105_27` `105_32` `111_03` `111_06` `111_07` `111_08` `113_13` `115_06` `127_03` `127_04` `128_02` `132_45` `133_01` `136_01` `13_33` `13_35` `140_01` `140_03` `140_04` `16_55` `20_06` `22_03` `22_04` `22_06` `22_10` `22_11` `23_03` `23_04` `23_06` `23_10` `23_11` `35_20` `37_01` `69_35` `77_04` `77_09` `77_16` `79_71` `79_73` `81_08` `82_08` `82_10` `90_16` `90_18` `91_19`
- 두 사람 동작 기록 InterHuman (Hugging Face `Hang19/Interhuman`의 `motions.zip`) → `assets/mocap/interhuman/`. 포옹의 출발 자세를 고를 때만 썼고, 지금 자세는 직접 계산한 것이라 `state/data/work/pair/V20.npz`에 들어 있습니다.

## 소리·글꼴

- 악기 소리(npm): `tonejs-instrument-{cello,contrabass,flute,french-horn,harp,violin}-mp3`, `@audio-samples/piano-velocity{4,8,10}` → `assets/inst/`, `assets/_audio-samples_piano-velocity*/`
- 효과음: npm `sfx-brain-kit` 1.0.1, freesound 8개(물방울 2, 냉장고, 심장 박동, 종이 2, 비 2)
- 편지 손글씨 글꼴: `python scripts/npmfont.py`로 받은 `yun-bong-gil`, `kcc-sonkeechung` → `assets/fonts_hand/` (편지를 다시 쓸 때만 필요합니다. 완성된 글씨는 `state/letter/`에 있습니다)
- 비교 이미지 글꼴: npm `pretendard` → `fonts/pretendard/`

## 그 밖

- npm: `ara3d-data` 1.4.0, `@pmndrs/assets` 1.7.0, `humanforge` 0.9.0 (초기 시험용)
- Blender: `human-base-meshes-bundle-v1.4.1.zip`, `classroom.zip` (초기 시험용)
- 표정 연기를 옮길 때 쓴 Pexels 영상 번호: `11025442` `11945569` `31042229` `31988635` `6067847` `6716513` `7357292` `8342362` `8631661` `6924680` (결과는 `state/data/perf/fit_all.npz`에 있습니다)
