using System;
using System.Collections.Generic;
using UnityEngine;

namespace ClaudeWorkflow
{
    /// <summary>Which light mesh replaces which original. The light meshes are stored inside this asset.</summary>
    public class LightModel : ScriptableObject
    {
        [Serializable]
        public class Pair { public Mesh original, light; }

        public List<Pair> pairs = new List<Pair>();
    }
}
