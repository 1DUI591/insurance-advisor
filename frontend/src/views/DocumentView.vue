<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Refresh, UploadFilled } from '@element-plus/icons-vue'
import {
  deleteDocument,
  INSURANCE_TYPES,
  listDocuments,
  uploadDocument,
  type DocumentItem,
} from '../api/documents'

const documents = ref<DocumentItem[]>([])
const loading = ref(false)
const uploading = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const selectedFileName = ref('')

const form = reactive({
  insurance_type: 'critical',
  product_name: '',
  clause_no: '',
  clause_version: '',
  effective_date: '',
  is_active: true,
})

const statusLabels: Record<string, string> = {
  pending: '排队中',
  parsing: '解析中',
  chunking: '切块中',
  embedding: '向量化中',
  done: '已入库',
  failed: '失败',
}

const statusTypes: Record<string, 'success' | 'warning' | 'info' | 'danger'> = {
  done: 'success',
  failed: 'danger',
  pending: 'info',
  parsing: 'warning',
  chunking: 'warning',
  embedding: 'warning',
}

async function refresh(): Promise<void> {
  loading.value = true
  try {
    documents.value = await listDocuments()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '加载文档失败')
  } finally {
    loading.value = false
  }
}

onMounted(refresh)

function handleFileChange(event: Event): void {
  const target = event.target as HTMLInputElement
  selectedFileName.value = target.files?.[0]?.name ?? ''
}

async function handleUpload(): Promise<void> {
  const file = fileInput.value?.files?.[0]
  if (!file) {
    ElMessage.warning('请选择要上传的条款文件')
    return
  }
  const payload = new FormData()
  payload.append('file', file)
  payload.append('insurance_type', form.insurance_type)
  payload.append('product_name', form.product_name)
  payload.append('clause_no', form.clause_no)
  payload.append('clause_version', form.clause_version)
  payload.append('effective_date', form.effective_date)
  payload.append('is_active', String(form.is_active))

  uploading.value = true
  try {
    await uploadDocument(payload)
    ElMessage.success('上传成功，后台正在解析入库')
    if (fileInput.value) {
      fileInput.value.value = ''
    }
    selectedFileName.value = ''
    await refresh()
    window.setTimeout(refresh, 3000)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '上传失败')
  } finally {
    uploading.value = false
  }
}

async function handleDelete(item: DocumentItem): Promise<void> {
  try {
    await ElMessageBox.confirm(
      `确定删除「${item.filename}」及其向量数据吗？`,
      '删除确认',
      { type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await deleteDocument(item.id)
    ElMessage.success('已删除')
    await refresh()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

function insuranceLabel(value: string): string {
  return INSURANCE_TYPES.find((item) => item.value === value)?.label ?? value
}
</script>

<template>
  <div class="documents-page">
    <section class="panel">
      <h3 class="panel-title">上传保险条款</h3>
      <div class="upload-form">
        <el-form-item label="条款文件">
          <input ref="fileInput" type="file" accept=".pdf,.docx,.pptx" @change="handleFileChange" />
        </el-form-item>
        <el-form-item label="险种">
          <el-select v-model="form.insurance_type" style="width: 100%">
            <el-option
              v-for="item in INSURANCE_TYPES"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="产品名称">
          <el-input v-model="form.product_name" placeholder="如：安心重疾险" />
        </el-form-item>
        <el-form-item label="条款编号">
          <el-input v-model="form.clause_no" placeholder="如：AX-CI-2024-002" />
        </el-form-item>
        <el-form-item label="版本号">
          <el-input v-model="form.clause_version" placeholder="如：2024版" />
        </el-form-item>
        <el-form-item label="生效日期">
          <el-date-picker
            v-model="form.effective_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="在售状态">
          <el-switch v-model="form.is_active" active-text="在售" inactive-text="停售" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="UploadFilled" :loading="uploading" @click="handleUpload">
            上传并入库
          </el-button>
          <span v-if="selectedFileName" class="source-meta">{{ selectedFileName }}</span>
        </el-form-item>
      </div>
    </section>

    <section class="panel">
      <div class="table-toolbar">
        <h3 class="panel-title" style="margin: 0">已上传条款</h3>
        <el-button :icon="Refresh" :loading="loading" @click="refresh">刷新</el-button>
      </div>
      <el-table :data="documents" v-loading="loading" stripe>
        <el-table-column prop="filename" label="文件" min-width="180" show-overflow-tooltip />
        <el-table-column prop="product_name" label="产品" min-width="130" show-overflow-tooltip />
        <el-table-column label="险种" width="90">
          <template #default="{ row }">{{ insuranceLabel(row.insurance_type) }}</template>
        </el-table-column>
        <el-table-column label="条款编号 / 版本" min-width="170">
          <template #default="{ row }">
            {{ row.clause_no || '—' }}<br />
            <span class="source-meta">{{ row.clause_version || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tooltip v-if="row.status === 'failed'" :content="row.error_message || '未知错误'">
              <el-tag type="danger" size="small">失败</el-tag>
            </el-tooltip>
            <el-tag v-else :type="statusTypes[row.status] || 'info'" size="small">
              {{ statusLabels[row.status] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="parent_chunk_count" label="父块数" width="80" />
        <el-table-column label="操作" width="90">
          <template #default="{ row }">
            <el-button type="danger" link :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>
