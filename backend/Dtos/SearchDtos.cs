namespace CandidateSearch.Api.Dtos;

public sealed class CandidateSearchQuery
{
    public int? MinAge { get; set; }
    public int? MaxAge { get; set; }
    public string? Gender { get; set; }
    public string? Location { get; set; }
    public string? Education { get; set; }
    public DateOnly? CreatedFrom { get; set; }
    public DateOnly? CreatedTo { get; set; }
    public DateOnly? LastLoginFrom { get; set; }
    public DateOnly? LastLoginTo { get; set; }
    public string? SortBy { get; set; }
    public string? SortOrder { get; set; }
    public int Page { get; set; } = 1;
    public int PageSize { get; set; } = 20;
}

public sealed class CandidateItemDto
{
    public long Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public int Age { get; set; }
    public string Gender { get; set; } = string.Empty;
    public string Education { get; set; } = string.Empty;
    public string Location { get; set; } = string.Empty;
    public string CreatedAt { get; set; } = string.Empty;
    public string? LastLoginAt { get; set; }
}

public sealed class PagedSearchResponse
{
    public int Page { get; set; }
    public int PageSize { get; set; }
    public long TotalCount { get; set; }
    public IReadOnlyList<CandidateItemDto> Items { get; set; } = [];
}
