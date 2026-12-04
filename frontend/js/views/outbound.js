const ViewOutbound = {
  props: { canWrite: Boolean },
  emits: ["msg"],
  data() {
    return {
      formal: [],
      bins: [],
      form: { shipment_code: "", bin_id: null, sheet_count: 100, tare_kg: 0 },
    };
  },
  async mounted() {
    await this.reload();
  },
  methods: {
    async reload() {
      try {
        const [f, b] = await Promise.all([BarkApi.outboundFormal(), BarkApi.bins()]);
        this.formal = f.items || [];
        this.bins = b.items || [];
      } catch (e) {
        this.$emit("msg", e.message);
      }
    },
    async align() {
      try {
        await BarkApi.outboundAlign({
          shipment_code: this.form.shipment_code,
          bin_id: Number(this.form.bin_id),
          sheet_count: Number(this.form.sheet_count),
          tare_kg: Number(this.form.tare_kg),
        });
        this.$emit("msg", "出库张数与称重皮重已同笔对齐");
        await this.reload();
      } catch (e) {
        this.$emit("msg", e.message);
      }
    },
  },
  template: `
  <div>
    <div class="panel">
      <h3>出库张数 · 正式双边栏</h3>
      <p style="font-size:0.82rem;color:#c4a574">张数与皮重须同笔对齐；只写一边的脏行不得留在正式区。</p>
      <table class="data">
        <thead><tr><th>出库单</th><th>库位</th><th>张数</th><th>皮重kg</th><th>对齐</th><th>经手</th></tr></thead>
        <tbody>
          <tr v-for="r in formal" :key="r.id">
            <td>{{ r.shipment_code }}</td><td>{{ r.bin_code || r.bin_id }}</td>
            <td>{{ r.sheet_count === null ? '—' : r.sheet_count }}</td>
            <td>{{ r.tare_kg === null ? '—' : r.tare_kg }}</td>
            <td><span class="tag" :class="r.aligned ? 'ok' : 'bad'">{{ r.aligned ? '已对齐' : '双影' }}</span></td>
            <td>{{ r.operator }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="panel" v-if="canWrite">
      <h3>张数皮重闸 · 同笔对齐</h3>
      <div class="row">
        <label>出库单号<input v-model="form.shipment_code"/></label>
        <label>库位<select v-model="form.bin_id"><option :value="null">选择</option>
          <option v-for="b in bins" :key="b.id" :value="b.id">{{ b.bin_code }}</option></select></label>
        <label>张数<input type="number" v-model.number="form.sheet_count"/></label>
        <label>皮重kg<input type="number" step="0.1" v-model.number="form.tare_kg"/></label>
        <button class="btn" @click="align">同笔对齐</button>
      </div>
    </div>
  </div>
  `,
};
