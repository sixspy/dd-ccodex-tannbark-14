const ViewWeigh = {
  props: { canWrite: Boolean },
  emits: ["msg"],
  data() {
    return { shadow: [], form: { shipment_code: "" } };
  },
  async mounted() {
    await this.reload();
  },
  methods: {
    async reload() {
      try {
        const r = await BarkApi.weighShadow();
        this.shadow = r.items || [];
      } catch (e) {
        this.$emit("msg", e.message);
      }
    },
    async promote(code) {
      try {
        await BarkApi.weighPromote({ shipment_code: code });
        this.$emit("msg", "影子笔已原子升正");
        await this.reload();
      } catch (e) {
        this.$emit("msg", e.message);
      }
    },
  },
  template: `
  <div>
    <div class="panel">
      <h3>称重皮重 · 影子对账匣</h3>
      <p style="font-size:0.82rem;color:#c4a574">双影静默沉底；正式双边栏升正前不计入对齐。</p>
      <table class="data">
        <thead><tr><th>出库单</th><th>张数侧</th><th>皮重侧</th><th>来源</th><th>升正</th><th></th></tr></thead>
        <tbody>
          <tr v-for="r in shadow" :key="r.id">
            <td>{{ r.shipment_code }}</td><td>{{ r.count_side }}</td><td>{{ r.tare_side }}</td>
            <td>{{ r.source }}</td>
            <td><span class="tag" :class="r.promoted ? 'ok' : 'bad'">{{ r.promoted ? '已升正' : '影子' }}</span></td>
            <td><button class="btn" v-if="canWrite && !r.promoted" @click="promote(r.shipment_code)">原子升正</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
  `,
};
