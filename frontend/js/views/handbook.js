const ViewHandbook = {
  emits: ["msg"],
  data() {
    return { steps: [], tannins: [], glossary: [], incidents: [] };
  },
  async mounted() {
    try {
      const r = await BarkApi.handbook();
      this.steps = (r.data && r.data.steps) || [];
      this.tannins = (r.data && r.data.tannins) || [];
      this.incidents = (r.data && r.data.incidents) || [];
      this.glossary = r.glossary || [];
    } catch (e) {
      this.$emit("msg", e.message);
    }
  },
  template: `
  <div>
    <div class="panel" v-for="i in incidents" :key="i.code">
      <h3>事故交接簿 · {{ i.code }} · {{ i.incident }}</h3>
      <p style="font-size:0.86rem;line-height:1.8;color:#e8dcc8">
        主链路：{{ i.main_chain }}<br/>
        争用键：<strong style="color:#c4a574">{{ i.gate }}</strong><br/>
        正确性口径：{{ i.correctness }}<br/>
        取舍：{{ i.adjudication }}<br/>
        争用面：{{ i.race }}
      </p>
      <table class="data" style="margin-top:10px">
        <thead><tr><th>对照栏</th><th>事故面</th></tr></thead>
        <tbody>
          <tr><td>甲路径</td><td>{{ i.lane_a }}</td></tr>
          <tr><td>乙路径</td><td>{{ i.lane_b }}</td></tr>
        </tbody>
      </table>
      <div style="margin-top:10px">
        <div v-for="(c, idx) in i.commands" :key="idx" style="font-size:0.84rem;color:#c4a574">{{ c }}</div>
      </div>
    </div>
    <div class="panel">
      <h3>出库张数 · 称重皮重 · 对照栏</h3>
      <table class="data">
        <thead><tr><th>项</th><th>话术/口令</th></tr></thead>
        <tbody>
          <tr><td>出库张数回写</td><td>张数侧暂存 → 与皮重同事务提交 → 正式双边栏升正</td></tr>
          <tr><td>称重皮重回写</td><td>皮重侧补写 → 同事务对齐 → 单边即拒</td></tr>
          <tr><td>影子对账匣</td><td>/api/weigh/shadow 静默沉底；/api/weigh/promote 原子升正</td></tr>
        </tbody>
      </table>
    </div>
    <div class="panel">
      <h3>鞣制工序文书</h3>
      <table class="data">
        <thead><tr><th>步</th><th>工序</th><th>说明</th></tr></thead>
        <tbody>
          <tr v-for="s in steps" :key="s.step">
            <td>{{ s.step }}</td><td>{{ s.name }}</td><td>{{ s.desc }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="panel">
      <h3>鞣剂类型</h3>
      <table class="data">
        <thead><tr><th>代码</th><th>名称</th><th>pH带</th><th>备注</th></tr></thead>
        <tbody>
          <tr v-for="t in tannins" :key="t.code">
            <td>{{ t.code }}</td><td>{{ t.name }}</td><td>{{ t.ph_range }}</td><td>{{ t.note }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="panel">
      <h3>术语摘编</h3>
      <div class="glossary-list">
        <div v-for="g in glossary" :key="g.term" style="margin-bottom:8px">
          <strong style="color:#c4a574">{{ g.term }}</strong>：{{ g.defn }}
        </div>
      </div>
    </div>
  </div>
  `,
};