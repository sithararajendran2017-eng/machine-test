using System.Text;
using CandidateSearch.Api.Dtos;
using CandidateSearch.Api.Models;
using Dapper;
using Npgsql;

namespace CandidateSearch.Api.Data;

public sealed class CandidateRepository
{
    private readonly string _connectionString;

    public CandidateRepository(IConfiguration config)
    {
        _connectionString = config.GetConnectionString("DefaultConnection")
            ?? throw new InvalidOperationException("DefaultConnection is missing.");
    }

    private NpgsqlConnection OpenConnection() => new(_connectionString);

    public async Task<long?> GetTenantIdBySlugAsync(string slug)
    {
        const string sql = "SELECT id FROM tenants WHERE slug = @Slug AND is_active = TRUE LIMIT 1;";
        await using var conn = OpenConnection();
        return await conn.QuerySingleOrDefaultAsync<long?>(sql, new { Slug = slug });
    }

    public async Task<bool> EmailExistsAsync(long tenantId, string email)
    {
        const string sql = "SELECT EXISTS(SELECT 1 FROM candidates WHERE tenant_id = @TenantId AND LOWER(email) = LOWER(@Email));";
        await using var conn = OpenConnection();
        return await conn.ExecuteScalarAsync<bool>(sql, new { TenantId = tenantId, Email = email });
    }

    public async Task<long> CreateCandidateAsync(
        long tenantId,
        string email,
        string passwordHash,
        string name,
        short age,
        string gender,
        string location,
        string education)
    {
        const string sql = """
            INSERT INTO candidates (
                tenant_id, email, password_hash, name, age, gender, location, education, created_at
            )
            VALUES (
                @TenantId, @Email, @PasswordHash, @Name, @Age, @Gender, @Location, @Education, NOW()
            )
            RETURNING id;
            """;

        await using var conn = OpenConnection();
        return await conn.ExecuteScalarAsync<long>(sql, new
        {
            TenantId = tenantId,
            Email = email,
            PasswordHash = passwordHash,
            Name = name,
            Age = age,
            Gender = gender,
            Location = location,
            Education = education,
        });
    }

    public async Task<Candidate?> GetByEmailForLoginAsync(long tenantId, string email)
    {
        const string sql = """
            SELECT
                id AS Id,
                tenant_id AS TenantId,
                email AS Email,
                password_hash AS PasswordHash,
                name AS Name,
                age AS Age,
                gender AS Gender,
                location AS Location,
                education AS Education,
                created_at AS CreatedAt,
                last_login_at AS LastLoginAt
            FROM candidates
            WHERE tenant_id = @TenantId AND LOWER(email) = LOWER(@Email)
            LIMIT 1;
            """;

        await using var conn = OpenConnection();
        return await conn.QuerySingleOrDefaultAsync<Candidate>(sql, new { TenantId = tenantId, Email = email });
    }

    public async Task UpdateLastLoginAsync(long tenantId, long candidateId)
    {
        const string sql = "UPDATE candidates SET last_login_at = NOW() WHERE tenant_id = @TenantId AND id = @Id;";
        await using var conn = OpenConnection();
        await conn.ExecuteAsync(sql, new { TenantId = tenantId, Id = candidateId });
    }

    public async Task<PagedSearchResponse> SearchAsync(long tenantId, long currentUserId, CandidateSearchQuery q)
    {
        var page = Math.Max(1, q.Page);
        var pageSize = Math.Clamp(q.PageSize, 1, 100);
        var offset = (page - 1) * pageSize;

        var where = new StringBuilder("WHERE tenant_id = @TenantId AND id <> @CurrentUserId");
        var parameters = new DynamicParameters();
        parameters.Add("TenantId", tenantId);
        parameters.Add("CurrentUserId", currentUserId);
        parameters.Add("PageSize", pageSize);
        parameters.Add("Offset", offset);

        if (q.MinAge.HasValue)
        {
            where.Append(" AND age >= @MinAge");
            parameters.Add("MinAge", q.MinAge.Value);
        }

        if (q.MaxAge.HasValue)
        {
            where.Append(" AND age <= @MaxAge");
            parameters.Add("MaxAge", q.MaxAge.Value);
        }

        if (!string.IsNullOrWhiteSpace(q.Gender))
        {
            where.Append(" AND LOWER(gender) = LOWER(@Gender)");
            parameters.Add("Gender", q.Gender.Trim());
        }

        if (!string.IsNullOrWhiteSpace(q.Location))
        {
            where.Append(" AND location ILIKE @Location");
            parameters.Add("Location", $"%{q.Location.Trim()}%");
        }

        if (!string.IsNullOrWhiteSpace(q.Education))
        {
            var eduList = q.Education
                .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .ToArray();

            if (eduList.Length > 0)
            {
                // PostgreSQL ANY(@EducationList) compiles to a single IN-equivalent scan
                where.Append(" AND education = ANY(@EducationList)");
                parameters.Add("EducationList", eduList);
            }
        }

        if (q.CreatedFrom.HasValue)
        {
            where.Append(" AND created_at >= @CreatedFrom");
            parameters.Add("CreatedFrom", q.CreatedFrom.Value.ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc));
        }

        if (q.CreatedTo.HasValue)
        {
            // Inclusive of the full end date
            where.Append(" AND created_at < @CreatedToExclusive");
            parameters.Add("CreatedToExclusive", q.CreatedTo.Value.AddDays(1).ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc));
        }

        if (q.LastLoginFrom.HasValue || q.LastLoginTo.HasValue)
        {
            // Never-logged-in candidates (NULL) never match a last-login filter
            where.Append(" AND last_login_at IS NOT NULL");

            if (q.LastLoginFrom.HasValue)
            {
                where.Append(" AND last_login_at >= @LastLoginFrom");
                parameters.Add("LastLoginFrom", q.LastLoginFrom.Value.ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc));
            }

            if (q.LastLoginTo.HasValue)
            {
                where.Append(" AND last_login_at < @LastLoginToExclusive");
                parameters.Add("LastLoginToExclusive", q.LastLoginTo.Value.AddDays(1).ToDateTime(TimeOnly.MinValue, DateTimeKind.Utc));
            }
        }

        var sortDir = string.Equals(q.SortOrder, "asc", StringComparison.OrdinalIgnoreCase) ? "ASC" : "DESC";
        var orderBy = (q.SortBy?.ToLowerInvariant()) switch
        {
            "lastloginat" => $"last_login_at {sortDir} NULLS LAST, id {sortDir}",
            "age" => $"age {sortDir}, id {sortDir}",
            _ => $"created_at {sortDir}, id {sortDir}",
        };

        var countSql = $"SELECT COUNT(*) FROM candidates {where};";
        var itemsSql = $"""
            SELECT
                id AS Id,
                name AS Name,
                age AS Age,
                gender AS Gender,
                education AS Education,
                location AS Location,
                to_char(created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD') AS CreatedAt,
                CASE
                    WHEN last_login_at IS NULL THEN NULL
                    ELSE to_char(last_login_at AT TIME ZONE 'UTC', 'YYYY-MM-DD')
                END AS LastLoginAt
            FROM candidates
            {where}
            ORDER BY {orderBy}
            LIMIT @PageSize OFFSET @Offset;
            """;

        await using var conn = OpenConnection();
        var totalCount = await conn.ExecuteScalarAsync<long>(countSql, parameters);
        var items = (await conn.QueryAsync<CandidateItemDto>(itemsSql, parameters)).ToList();

        return new PagedSearchResponse
        {
            Page = page,
            PageSize = pageSize,
            TotalCount = totalCount,
            Items = items,
        };
    }
}
