using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace Animas.EditorTools
{
    // Menu "Ánimas/Aplicar estilo de terror a la interfaz": gives the HUD and every menu the look of the
    // title screen (blood red, bone white, reddish black). It swaps the old palette color by color (the
    // gold of keys and buttons, the cold gray of panels...), adds a thin dark-red outline to bars and
    // slots, makes titles red and spaced, and puts a permanent dark vignette at the back of the HUD.
    // Colors that are not in the old palette (icons, the ritual's blue, the note's paper) are left alone.
    public static class UiTheme
    {
        public static readonly Color Blood = new Color(0.72f, 0.07f, 0.05f);
        public static readonly Color DarkBlood = new Color(0.36f, 0.03f, 0.02f);
        public static readonly Color Bone = new Color(0.86f, 0.82f, 0.74f);
        public static readonly Color Panel = new Color(0.04f, 0.02f, 0.02f);

        static readonly string[] Prefabs =
        {
            "Assets/_Project/Prefabs/UI/PF_HUD.prefab",
            "Assets/_Project/Prefabs/UI/PF_PauseMenu.prefab",
            "Assets/_Project/Prefabs/UI/PF_DeathScreen.prefab",
            "Assets/_Project/Prefabs/UI/PF_VictoryScreen.prefab",
            "Assets/_Project/Prefabs/UI/PF_OptionsPanel.prefab",
            "Assets/_Project/Prefabs/UI/PF_Notifications.prefab",
            "Assets/_Project/Prefabs/UI/PF_InteractionPrompt.prefab",
        };

        [MenuItem("Ánimas/Aplicar estilo de terror a la interfaz")]
        public static void Apply()
        {
            foreach (string path in Prefabs)
            {
                GameObject root = PrefabUtility.LoadPrefabContents(path);
                foreach (Image image in root.GetComponentsInChildren<Image>(true)) Restyle(image);
                foreach (TMP_Text text in root.GetComponentsInChildren<TMP_Text>(true)) Restyle(text);
                foreach (Selectable s in root.GetComponentsInChildren<Selectable>(true)) Restyle(s);
                if (path.EndsWith("PF_HUD.prefab")) AddVignette(root.transform);
                RestyleScripts(root);
                PrefabUtility.SaveAsPrefabAsset(root, path);
                PrefabUtility.UnloadPrefabContents(root);
            }
            Debug.Log("[UiTheme] interface restyled");
        }

        // Old color (RGB, alpha kept) -> new color.
        static readonly Dictionary<string, Color> Swap = new Dictionary<string, Color>
        {
            { "C9A326", Blood },                            // gold: keys, item names, buttons
            { "E8E0D4", Bone },                             // old off-white text
            { "0E0F12", Panel },                            // cold gray panels and slots
            { "B2261F", new Color(0.55f, 0.04f, 0.03f) },   // health: deeper blood
            { "14120F", Bone },                             // dark text that sat on gold buttons
        };

        static bool TrySwap(Color old, out Color result)
        {
            string key = ColorUtility.ToHtmlStringRGB(old);
            if (Swap.TryGetValue(key, out Color c)) { result = new Color(c.r, c.g, c.b, old.a); return true; }
            result = old;
            return false;
        }

        static void Restyle(Image image)
        {
            bool isButton = image.GetComponent<Button>() != null;
            if (isButton && ColorUtility.ToHtmlStringRGB(image.color) == "C9A326")
                image.color = new Color(DarkBlood.r, DarkBlood.g, DarkBlood.b, 0.9f);   // gold buttons -> dark blood
            else if (image.name == "Fill" && image.transform.parent.name == "StaminaBar")
                image.color = new Color(0.62f, 0.57f, 0.47f);                             // stamina: dull bone
            else if (TrySwap(image.color, out Color c))
                image.color = c;

            // Bars and slots get a thin dark-red edge, like old blood.
            bool framed = image.name.EndsWith("Bar") || image.name.StartsWith("Slot") || image.name.StartsWith("Arma");
            if (framed && image.GetComponent<Outline>() == null)
            {
                var outline = image.gameObject.AddComponent<Outline>();
                outline.effectColor = new Color(DarkBlood.r, DarkBlood.g, DarkBlood.b, 0.9f);
                outline.effectDistance = new Vector2(2f, -2f);
            }
        }

        static void Restyle(TMP_Text text)
        {
            if (TrySwap(text.color, out Color c)) text.color = c;
            // Panel titles and big screen titles in blood red, spaced like the game's title.
            if (text.name == "Title" && text.fontSize >= 30)
            {
                text.color = Blood;
                text.characterSpacing = 4f;
            }
        }

        static void Restyle(Selectable selectable)
        {
            ColorBlock colors = selectable.colors;
            colors.highlightedColor = new Color(0.75f, 0.35f, 0.32f);
            colors.selectedColor = new Color(0.75f, 0.35f, 0.32f);
            colors.pressedColor = new Color(0.45f, 0.12f, 0.1f);
            selectable.colors = colors;
        }

        // Some colors are set by scripts while playing (the bars' fill, a slot's background), so they are
        // changed in those scripts' fields. Backgrounds behind an outline must be nearly opaque: an outline
        // draws copies of the image behind it, and a see-through background would show them as red fill.
        static void RestyleScripts(GameObject root)
        {
            foreach (MonoBehaviour mb in root.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (mb == null) continue;
                var so = new SerializedObject(mb);
                SetColor(so, "normalColor", new Color(0.05f, 0.02f, 0.02f, 0.92f));
                SetColor(so, "selectedColor", new Color(0.5f, 0.07f, 0.05f, 0.95f));
                SetColor(so, "healthColor", new Color(0.55f, 0.04f, 0.03f));
                SetColor(so, "lowHealthColor", new Color(0.9f, 0.1f, 0.06f));
                SetColor(so, "staminaColor", new Color(0.62f, 0.57f, 0.47f));
                SetColor(so, "exhaustedColor", new Color(0.36f, 0.12f, 0.08f));
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            foreach (Image image in root.GetComponentsInChildren<Image>(true))
                if (image.GetComponent<Outline>() != null && image.color.a < 0.9f)
                    image.color = new Color(Panel.r, Panel.g, Panel.b, 0.92f);
        }

        static void SetColor(SerializedObject so, string field, Color color)
        {
            SerializedProperty p = so.FindProperty(field);
            if (p != null && p.propertyType == SerializedPropertyType.Color) p.colorValue = color;
        }

        // A soft dark border on the whole screen: the edges of the view are always a bit darker.
        static void AddVignette(Transform hud)
        {
            Transform old = hud.Find("Vineta_Terror");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var go = new GameObject("Vineta_Terror", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            go.transform.SetParent(hud, false);
            go.transform.SetAsFirstSibling();   // behind every other HUD element
            var rt = (RectTransform)go.transform;
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.offsetMin = rt.offsetMax = Vector2.zero;
            var image = go.GetComponent<Image>();
            image.sprite = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/_Project/UI/Sprites/UI_Vineta.png");
            image.color = new Color(0f, 0f, 0f, 0.55f);
            image.raycastTarget = false;
        }
    }
}
